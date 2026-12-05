"""Use temporary libraries and user profiles. No test reads real credentials."""
import ast
from concurrent.futures import Future
import gc
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import Mock, patch

import dialogs
import jm_login
import jm_source
from jm_login import JMLoginCredentials
from library_store import read_session, write_session


class KeyLocationTests(unittest.TestCase):
    def test_platform_paths_and_relative_environment_fallbacks(self):
        home = Path.cwd() / "example home"
        custom = home / "user data"
        cases = (
            ("win32", {"LOCALAPPDATA": str(custom)}, custom),
            ("win32", {"LOCALAPPDATA": ""}, home / "AppData" / "Local"),
            ("darwin", {}, home / "Library" / "Application Support"),
            ("linux", {"XDG_DATA_HOME": str(custom)}, custom),
            ("linux", {"XDG_DATA_HOME": "relative"}, home / ".local" / "share"),
        )
        for platform, env, expected in cases:
            with self.subTest(platform=platform, env=env), patch("jm_login.sys.platform", platform), \
                    patch("jm_login.Path.home", return_value=home), patch.dict(os.environ, env):
                self.assertEqual(jm_login.key_directory(), expected / "JMFolio" / "login-keys")


class IsolatedLoginTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.library = self.base / "library"
        self.library.mkdir()
        keys = patch("jm_login.key_directory", return_value=self.base / "profile" / "login-keys")
        self.key_directory = keys.start()
        self.addCleanup(keys.stop)
        legacy = patch("jm_login._legacy_keyring")
        self.legacy = legacy.start()
        self.addCleanup(legacy.stop)


class CredentialsTests(IsolatedLoginTests):
    def test_save_reopen_logout_and_forget(self):
        saved = JMLoginCredentials(self.library)
        self.assertIsNone(saved.read())
        saved.forget()
        self.assertFalse(saved.key_file.parent.exists())
        pair = ("测试读者", 'example "password"')
        saved.save(*pair)
        (encrypted,) = self.library.glob(".jm-login-*.enc")
        first = encrypted.read_bytes()
        self.assertTrue(first.startswith(jm_login.FORMAT))
        for value in pair:
            self.assertNotIn(value.encode(), first)
        self.assertEqual(len(saved.key_file.read_bytes()), 32)
        if os.name == "posix":
            self.assertEqual(saved.key_file.stat().st_mode & 0o077, 0)
        saved.save(*pair)
        self.assertNotEqual(first, encrypted.read_bytes())
        write_session(self.library, {"username": pair[0], "cookies": {"AVS": "example-session"}})
        write_session(self.library, None)
        reopened = JMLoginCredentials(self.library)
        self.assertIsNone(read_session(self.library))
        self.assertEqual(reopened.read(), pair)
        reopened.forget()
        reopened.forget()
        self.assertIsNone(saved.read())
        self.assertEqual(list(self.library.iterdir()), [])
        self.assertFalse(saved.key_file.exists())
        self.legacy.assert_not_called()

    def test_tampering_and_losing_a_key_do_not_reveal_the_login(self):
        saved = JMLoginCredentials(self.library)
        saved.save("reader", "example secret")
        (encrypted,) = self.library.iterdir()
        raw = encrypted.read_bytes()
        for damaged in (raw[:-1], raw[:-1] + bytes([raw[-1] ^ 1]), b"plaintext", bytes(jm_login.MAX_FILE + 1)):
            encrypted.write_bytes(damaged)
            with self.assertRaises(ValueError):
                saved.read()
        encrypted.write_bytes(raw)
        saved.key_file.unlink()
        self.assertIsNone(saved.read())
        self.assertFalse(saved.key_file.exists())
        saved.key_file.write_bytes(b"broken")
        with self.assertRaises(ValueError):
            saved.read()
        saved.save("new reader", "replacement")
        self.assertEqual(saved.read(), ("new reader", "replacement"))

    def test_other_libraries_and_local_users_have_independent_logins(self):
        first = JMLoginCredentials(self.library)
        first.save("reader one", "one")
        other_folder = self.base / "other library"
        other_folder.mkdir()
        other = JMLoginCredentials(other_folder)
        self.assertIsNone(other.read())
        other.save("reader two", "two")
        self.assertNotEqual(first.key_file.read_bytes(), other.key_file.read_bytes())
        self.key_directory.return_value = self.base / "another profile" / "login-keys"
        second = JMLoginCredentials(self.library)
        self.assertIsNone(second.read())
        second.save("reader three", "three")
        second.forget()
        self.assertEqual(first.read(), ("reader one", "one"))
        first.forget()
        self.assertEqual(other.read(), ("reader two", "two"))
        self.legacy.assert_not_called()

    def test_never_places_a_key_inside_the_library(self):
        self.key_directory.return_value = self.library / "private"
        with self.assertRaises(ValueError):
            JMLoginCredentials(self.library).save("reader", "example")
        self.assertEqual(list(self.library.iterdir()), [])

    def test_migration_verifies_before_removing_only_the_matching_legacy_entry(self):
        saved = JMLoginCredentials(self.library)
        vault = self.legacy.return_value
        vault.get_password.return_value = None
        self.assertEqual(saved.migrate_legacy(), "missing")
        self.assertFalse(saved.key_file.exists())
        pair = ("old reader", "old demo password")
        vault.get_password.return_value = json.dumps(pair)
        with patch.object(saved, "read", side_effect=ValueError("damaged")):
            with self.assertRaises(ValueError):
                saved.migrate_legacy()
        vault.delete_password.assert_not_called()
        vault.delete_password.side_effect = OSError("locked")
        self.assertEqual(saved.migrate_legacy(), "copied")
        self.assertEqual(saved.read(), pair)
        vault.delete_password.side_effect = None
        self.assertEqual(saved.migrate_legacy(), "moved")
        slot = ("JMFolio JMComic " + saved.scope, "login")
        vault.get_password.assert_called_with(*slot)
        vault.delete_password.assert_called_with(*slot)
        self.assertEqual(JMLoginCredentials(self.library).read(), pair)


class LoginDialogTests(IsolatedLoginTests):
    @classmethod
    def setUpClass(cls):
        # folio.py opens a library at import. Exercise its actual login and logout handlers in isolation.
        source = Path(__file__).resolve().parents[1] / "folio.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in {"log_in", "log_out"}]
        cls.handlers = compile(tree, str(source), "exec")

    @classmethod
    def tearDownClass(cls):
        # Dispose of Tk variables on the main thread before the network tests start their workers.
        gc.collect()

    def setUp(self):
        super().setUp()
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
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
        self.addCleanup(self.ui.clear)

    def open_form(self, again=False):
        self.ui["log_in"](again=again)
        self.find_widgets()

    def find_widgets(self):
        self.window = next(w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel))
        def children(parent):
            for child in parent.winfo_children():
                yield child
                yield from children(child)
        widgets = list(children(self.window))
        self.name, self.password = [w for w in widgets if isinstance(w, ttk.Entry)]
        buttons = {w.cget("text"): w for w in widgets if isinstance(w, (ttk.Button, ttk.Checkbutton))}
        self.login = buttons["Log in"]
        self.migrate = buttons.get("Move previous login")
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
        self.legacy.assert_not_called()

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

    def test_login_with_remember_unchecked_creates_no_login_file_or_key(self):
        self.open_form()
        self.name.insert(0, "manual reader")
        self.password.insert(0, "example")
        self.login.invoke()
        self.assertEqual(self.ui["JM"].user, "manual reader")
        self.assertIsNotNone(read_session(self.library))
        self.assertEqual(list(self.library.glob(".jm-login-*.enc")), [])
        self.assertFalse(self.key_directory.return_value.exists())
        self.legacy.assert_not_called()

    def test_damaged_file_can_be_replaced_by_a_successful_manual_login(self):
        saved = JMLoginCredentials(self.library)
        saved.save("previous", "old demo password")
        (encrypted,) = self.library.glob(".jm-login-*.enc")
        encrypted.write_bytes(b"corrupt")
        self.open_form()
        self.assertEqual((self.name.get(), self.password.get()), ("", ""))
        self.assertFalse(self.remember.instate(["disabled"]))
        self.name.insert(0, "reader")
        self.password.insert(0, "demo pass")
        self.remember.invoke()
        self.login.invoke()
        self.assertEqual(self.ui["JM"].user, "reader")
        self.assertIsNotNone(read_session(self.library))
        self.assertEqual(saved.read(), ("reader", "demo pass"))
        self.legacy.assert_not_called()

    def test_migration_fills_the_form_without_attempting_a_login(self):
        self.legacy.return_value.get_password.return_value = json.dumps(["previous", "old demo password"])
        self.open_form()
        self.legacy.assert_not_called()
        self.migrate.invoke()
        self.find_widgets()
        self.assertEqual((self.name.get(), self.password.get()), ("previous", "old demo password"))
        self.assertTrue(self.remember.instate(["selected"]))
        self.assertIsNone(self.migrate)
        self.request.assert_not_called()

    def test_relogin_for_another_account_starts_blank_and_a_file_write_error_still_allows_login(self):
        saved = JMLoginCredentials(self.library)
        saved.save("first reader", "first demo pass")
        self.ui["JM"].restore_session({"username": "second reader", "cookies": {"AVS": "expired"}, "user_id": "8"})
        self.open_form(again=True)
        self.assertEqual((self.name.get(), self.password.get()), ("second reader", ""))
        self.assertFalse(self.remember.instate(["selected"]))
        self.password.insert(0, "second demo pass")
        self.remember.invoke()
        with patch("jm_login.atomic", side_effect=OSError("read only")):
            self.login.invoke()
        self.ui["messagebox"].showwarning.assert_called_once()
        self.assertEqual(self.ui["JM"].session_data()["cookies"], {"AVS": "demo"})
        self.assertEqual(saved.read(), ("first reader", "first demo pass"))
