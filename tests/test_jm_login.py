"""Remembered JM logins use an isolated keyring in these tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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
