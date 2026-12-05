"""Remembered JM logins use an isolated keyring in these tests."""
import ast
from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import Mock, patch

import dialogs
import jm_source
from library_store import JMLoginCredentials, read_session, write_session


class MemoryKeyring:
    def __init__(self):
        self.items = {}

    def get_password(self, service, entry):
        return self.items.get((service, entry))

    def set_password(self, service, entry, value):
        self.items[service, entry] = value

    def delete_password(self, service, entry):
        del self.items[service, entry]


class CredentialsTests(unittest.TestCase):
    def test_logout_reopen_replace_and_forget_are_scoped_to_one_library(self):
        with TemporaryDirectory() as folder, patch("library_store._jm_login_keyring", return_value=MemoryKeyring()):
            first = JMLoginCredentials(folder)
            other = JMLoginCredentials(Path(folder) / "another library")
            self.assertIsNone(first.read())
            first.save("读者", 'dummy "第一"')
            write_session(folder, {"username": "读者", "cookies": {"AVS": "example-session"}})
            write_session(folder, None)

            reopened = JMLoginCredentials(folder)
            self.assertIsNone(read_session(folder))
            self.assertEqual(reopened.read(), ("读者", 'dummy "第一"'))
            self.assertIsNone(other.read())
            other.save("other reader", "example 2")
            reopened.save("replacement", "dummy 3")
            self.assertEqual(first.read(), ("replacement", "dummy 3"))
            first.forget()
            first.forget()
            self.assertIsNone(reopened.read())
            self.assertEqual(other.read(), ("other reader", "example 2"))
            self.assertEqual(list(Path(folder).iterdir()), [])


class LoginDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # folio.py opens a library at import. Exercise its actual login and logout handlers in isolation.
        source = Path(__file__).resolve().parents[1] / "folio.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in {"log_in", "log_out"}]
        cls.handlers = compile(tree, str(source), "exec")

    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.library = Path(folder.name)
        self.vault = MemoryKeyring()
        use_vault = patch("library_store._jm_login_keyring", return_value=self.vault)
        use_vault.start()
        self.addCleanup(use_vault.stop)
        self.result = Future()
        self.result.set_result(None)
        def request(login, user, password):
            login.__self__.restore_session({"username": user, "cookies": {"AVS": "demo"}, "user_id": "7"})
            return self.result
        self.request = Mock(side_effect=request)
        self.root.after = lambda delay, callback: callback()
        self.ui = dict(tk=tk, ttk=ttk, root=self.root, dialogs=dialogs, WrapLabel=dialogs.WrapLabel, hint=Mock(),
                       tr=lambda s, **values: s.format(**values), messagebox=Mock(), jm_message=str,
                       JM=jm_source.Source(), jm_source=jm_source, jm_call=self.request, jm_futures=set(),
                       library=self.library, JMLoginCredentials=JMLoginCredentials, read_session=read_session,
                       write_session=write_session, search_mode=Mock(), say=Mock(), try_new_component=Mock(),
                       use_jm_session=lambda session: self.ui.update(JM=session))
        exec(self.handlers, self.ui)

    def open_form(self, again=False):
        self.ui["log_in"](again=again)
        self.window = next(w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel))
        def children(parent):
            for child in parent.winfo_children():
                yield child
                yield from children(child)
        widgets = list(children(self.window))
        self.name, self.password = [w for w in widgets if isinstance(w, ttk.Entry)]
        buttons = {w.cget("text"): w for w in widgets if isinstance(w, (ttk.Button, ttk.Checkbutton))}
        self.login = buttons["Log in"]
        self.remember = buttons["Remember account and password"]
        self.keep = buttons["Keep me logged in"]

    def test_one_click_after_logout_and_expiry_and_forget_without_signing_in(self):
        self.open_form()
        self.assertFalse(self.remember.instate(["selected"]))
        self.name.insert(0, "reader")
        self.password.insert(0, "demo pass")
        self.keep.invoke()
        self.remember.invoke()
        self.login.invoke()
        self.assertIsNone(read_session(self.library))
        self.ui["log_out"]()
        self.open_form()
        self.assertEqual((self.name.get(), self.password.get()), ("reader", "demo pass"))
        self.assertTrue(self.password.cget("show"))
        self.assertEqual(self.request.call_count, 1)
        self.login.invoke()
        self.assertEqual(self.request.call_args.args[1:], ("reader", "demo pass"))
        self.open_form(again=True)
        self.assertEqual((self.name.get(), self.password.get()), ("reader", "demo pass"))
        self.remember.invoke()
        self.window.destroy()
        self.ui["log_out"]()
        self.open_form()
        self.assertEqual((self.name.get(), self.password.get()), ("", ""))
        self.assertEqual(self.request.call_count, 2)

    def test_failed_account_change_preserves_saved_login_and_leaves_the_form_ready_to_retry(self):
        saved = JMLoginCredentials(self.library)
        saved.save("previous", "old demo pass")
        self.open_form()
        self.name.delete(0, "end")
        self.name.insert(0, "new account")
        self.assertEqual(self.password.get(), "")
        self.password.insert(0, "new demo pass")
        self.result = Future()
        self.result.set_exception(jm_source.LoginFailed())
        self.login.invoke()
        self.assertEqual(saved.read(), ("previous", "old demo pass"))
        self.assertEqual(self.password.get(), "new demo pass")
        self.assertFalse(self.login.instate(["disabled"]))
        self.result = Future()
        self.result.set_result(None)
        self.login.invoke()
        self.assertEqual(saved.read(), ("new account", "new demo pass"))

    def test_unavailable_keyring_allows_manual_login(self):
        with patch.object(self.vault, "get_password", side_effect=RuntimeError("locked")):
            self.open_form()
        self.assertTrue(self.remember.instate(["disabled"]))
        self.name.insert(0, "reader")
        self.password.insert(0, "demo pass")
        self.login.invoke()
        self.assertEqual(self.ui["JM"].user, "reader")
        self.assertIsNotNone(read_session(self.library))
        self.assertFalse(self.vault.items)

    def test_relogin_for_another_account_starts_blank_and_a_keyring_write_error_still_allows_login(self):
        saved = JMLoginCredentials(self.library)
        saved.save("first reader", "first demo pass")
        self.ui["JM"].restore_session({"username": "second reader", "cookies": {"AVS": "expired"}, "user_id": "8"})
        self.open_form(again=True)
        self.assertEqual((self.name.get(), self.password.get()), ("second reader", ""))
        self.assertFalse(self.remember.instate(["selected"]))
        self.password.insert(0, "second demo pass")
        self.remember.invoke()
        with patch.object(self.vault, "set_password", side_effect=RuntimeError("locked")):
            self.login.invoke()
        self.ui["messagebox"].showwarning.assert_called_once()
        self.assertEqual(self.ui["JM"].session_data()["cookies"], {"AVS": "demo"})
        self.assertEqual(saved.read(), ("first reader", "first demo pass"))
