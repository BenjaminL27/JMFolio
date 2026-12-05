"""Use temporary libraries and user profiles. No test reads real credentials."""
import ast
from concurrent.futures import Future
import gc
import hashlib
import json
import os
from pathlib import Path
import shutil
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


class IsolatedLoginTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.library = self.base / "library"
        self.library.mkdir()
        keys = patch("jm_login.legacy_key_directory", return_value=self.base / "profile" / "JMFolio" / "login-keys")
        self.legacy_directory = keys.start()
        self.addCleanup(keys.stop)
        legacy = patch("jm_login.legacy_keyring")
        self.legacy = legacy.start()
        self.addCleanup(legacy.stop)


class CredentialsTests(IsolatedLoginTests):
    def test_files_travel_with_library_and_forget_removes_both(self):
        saved = JMLoginCredentials(self.library)
        self.assertIsNone(saved.read())
        saved.forget()
        self.assertEqual(list(self.library.iterdir()), [])
        pair = ("测试读者", 'example "password"')
        saved.save(*pair)
        self.assertEqual({p.name for p in self.library.iterdir()}, {".jm-login.enc", ".jm-login.key"})
        first = saved.secret.file.read_bytes()
        for value in pair:
            self.assertNotIn(value.encode(), first)
        self.assertEqual(len(saved.secret.key_file.read_bytes()), 32)
        if os.name == "posix":
            self.assertEqual(saved.secret.key_file.stat().st_mode & 0o077, 0)
        saved.save(*pair)
        self.assertNotEqual(first, saved.secret.file.read_bytes())
        write_session(self.library, {"username": pair[0], "cookies": {"AVS": "example-session"}})
        write_session(self.library, None)
        self.assertIsNone(read_session(self.library))
        copied = JMLoginCredentials(shutil.copytree(self.library, self.base / "copied library"))
        self.assertEqual(copied.read(), pair)
        copied.forget()
        self.assertEqual(saved.read(), pair)
        moved = JMLoginCredentials(self.library.rename(self.base / "moved library"))
        self.assertEqual(moved.read(), pair)
        moved.forget()
        moved.forget()
        self.assertEqual(list(moved.folder.iterdir()), [])
        self.legacy_directory.assert_not_called()
        self.legacy.assert_not_called()

    def test_missing_key_or_damaged_file_never_falls_back_outside_the_library(self):
        saved = JMLoginCredentials(self.library)
        saved.save("reader", "test secret")
        raw = saved.secret.file.read_bytes()
        for damaged in (raw[:-1], raw[:-1] + bytes([raw[-1] ^ 1]), b"plaintext", bytes(jm_login.MAX_FILE + 1)):
            saved.secret.file.write_bytes(damaged)
            with self.assertRaises(ValueError):
                saved.read()
        saved.secret.file.write_bytes(raw)
        saved.secret.key_file.unlink()
        with self.assertRaises(FileNotFoundError):
            saved.read()
        saved.secret.key_file.write_bytes(b"broken")
        saved.save("new reader", "replacement")
        self.assertEqual(saved.read(), ("new reader", "replacement"))
        self.legacy_directory.assert_not_called()
        self.legacy.assert_not_called()

    def test_unwritable_library_does_not_fall_back_to_another_folder(self):
        saved = JMLoginCredentials(self.library)
        with patch("library_secret.atomic", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                saved.save("reader", "password")
        self.assertEqual(list(self.library.iterdir()), [])
        self.assertEqual(list(self.base.iterdir()), [self.library])
        self.legacy_directory.assert_not_called()
        self.legacy.assert_not_called()

    def test_failed_first_write_removes_its_staged_key(self):
        from library_store import atomic
        saved = JMLoginCredentials(self.library)
        def fail_on_ciphertext(path, data):
            if path == saved.secret.file:
                raise OSError("disk full")
            atomic(path, data)
        with patch("library_secret.atomic", side_effect=fail_on_ciphertext):
            with self.assertRaises(OSError):
                saved.save("reader", "password")
        self.assertEqual(list(self.library.iterdir()), [])

    def old_file(self, pair):
        from Crypto.Cipher import AES
        scope = hashlib.sha256(os.fsencode(os.path.normcase(str(self.library.resolve())))).hexdigest()
        directory = self.legacy_directory.return_value
        directory.mkdir(parents=True)
        key = os.urandom(32)
        key_file = directory / (scope + ".key")
        key_file.write_bytes(key)
        nonce = os.urandom(12)
        header = b"JMFolio-JMLogin/1\n"
        box = AES.new(key, AES.MODE_GCM, nonce=nonce)
        box.update(header + scope.encode("ascii"))
        data, tag = box.encrypt_and_digest(json.dumps(pair).encode())
        old_file = self.library / (".jm-login-" + hashlib.sha256(key).hexdigest()[:32] + ".enc")
        old_file.write_bytes(header + nonce + tag + data)
        return key_file, old_file

    def test_move_the_old_profile_key_and_remove_only_empty_owned_directories(self):
        pair = ("old reader", "example password")
        key, encrypted = self.old_file(pair)
        saved = JMLoginCredentials(self.library)
        self.assertIsNone(saved.read())
        self.assertTrue(key.is_file())
        with patch("library_secret.atomic", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                saved.migrate_legacy()
        self.assertTrue(key.is_file() and encrypted.is_file())
        self.assertEqual(saved.migrate_legacy(), "moved")
        self.assertEqual(saved.read(), pair)
        self.assertFalse(key.exists() or encrypted.exists() or key.parent.parent.exists())
        self.assertTrue((self.base / "profile").is_dir())
        self.legacy.assert_not_called()

    def test_other_libraries_old_keys_and_a_newer_saved_account_are_preserved(self):
        key, encrypted = self.old_file(("old", "password"))
        other = key.with_name("another-library.key")
        other.write_bytes(b"another key")
        saved = JMLoginCredentials(self.library)
        saved.save("other reader", "new password")
        self.assertEqual(saved.migrate_legacy(), "different")
        self.assertTrue(key.exists() and encrypted.exists())
        saved.forget()
        self.assertEqual(saved.migrate_legacy(), "moved")
        self.assertEqual(list(key.parent.iterdir()), [other])
        self.assertEqual(other.read_bytes(), b"another key")

    def test_orphan_key_is_only_deleted_after_explicit_confirmation(self):
        key, encrypted = self.old_file(("reader", "old password"))
        encrypted.unlink()
        saved = JMLoginCredentials(self.library)
        self.assertEqual(saved.migrate_legacy(), "orphan")
        self.assertTrue(key.is_file())
        self.assertEqual(saved.migrate_legacy(remove_orphan=True), "cleaned")
        self.assertFalse(key.exists())
        self.assertEqual(list(self.library.iterdir()), [])

    def test_keyring_migration_verifies_before_removing_the_matching_legacy_entry(self):
        saved = JMLoginCredentials(self.library)
        vault = self.legacy.return_value
        vault.get_password.return_value = None
        self.assertEqual(saved.migrate_legacy(), "missing")
        self.assertEqual(list(self.library.iterdir()), [])
        pair = ("old reader", "old demo password")
        vault.get_password.return_value = json.dumps(pair)
        with patch.object(saved, "read", side_effect=[None, ValueError("damaged")]):
            with self.assertRaises(ValueError):
                saved.migrate_legacy()
        vault.delete_password.assert_not_called()
        vault.delete_password.side_effect = OSError("locked")
        self.assertEqual(saved.migrate_legacy(), "copied")
        vault.delete_password.side_effect = None
        self.assertEqual(saved.migrate_legacy(), "moved")
        scope = hashlib.sha256(os.fsencode(os.path.normcase(str(self.library.resolve())))).hexdigest()
        vault.delete_password.assert_called_with("JMFolio JMComic " + scope, "login")
        self.assertEqual(saved.read(), pair)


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
        self.assertFalse((self.library / ".jm-login.enc").exists() or (self.library / ".jm-login.key").exists())
        self.legacy_directory.assert_not_called()
        self.legacy.assert_not_called()

    def test_damaged_file_can_be_replaced_by_a_successful_manual_login(self):
        saved = JMLoginCredentials(self.library)
        saved.save("previous", "old demo password")
        encrypted = self.library / ".jm-login.enc"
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
        self.assertIsNotNone(self.migrate)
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
        with patch("library_secret.atomic", side_effect=OSError("read only")):
            self.login.invoke()
        self.ui["messagebox"].showwarning.assert_called_once()
        self.assertEqual(self.ui["JM"].session_data()["cookies"], {"AVS": "demo"})
        self.assertEqual(saved.read(), ("first reader", "first demo pass"))
