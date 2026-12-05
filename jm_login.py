"""Saved JM logins for the selected library. Only explicit migration visits old storage locations."""
import errno
import hashlib
import json
import os
from pathlib import Path
import sys

from library_secret import LibrarySecret, MAX_FILE, decrypt, legacy_keyring, read_bytes

LEGACY_HEADER = b"JMFolio-JMLogin/1\n"


def legacy_key_directory():
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", ""))
        if not base.is_absolute():
            base = Path.home() / "AppData" / "Local"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", ""))
        if not base.is_absolute():
            base = Path.home() / ".local" / "share"
    return base / "JMFolio" / "login-keys"


def _pair(data):
    pair = json.loads(data)
    if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(v, str) and v for v in pair):
        raise ValueError("Invalid saved JM login")
    return tuple(pair)


def _remove_old_key(path):
    path.unlink()
    for directory in (path.parent, path.parent.parent):
        try:
            directory.rmdir()
        except OSError as error:
            if error.errno in (errno.ENOTEMPTY, errno.EEXIST):
                break
            raise


class JMLoginCredentials:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.secret = LibrarySecret(self.folder / ".jm-login")

    def read(self):
        raw = self.secret.read()
        return None if raw is None else _pair(raw)

    def save(self, account, password):
        raw = json.dumps([account, password], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.secret.save(raw)

    def forget(self):
        self.secret.forget()

    def migrate_legacy(self, *, remove_orphan=False):
        """Verify the portable copy before removing the matching entry. Never create a legacy key."""
        scope = hashlib.sha256(os.fsencode(os.path.normcase(str(self.folder)))).hexdigest()
        old_dir = legacy_key_directory()
        old_key = old_dir / (scope + ".key")
        try:
            key = read_bytes(old_key, 32)
        except FileNotFoundError:
            key = None
        if key is None:
            if remove_orphan:
                return "missing"
            vault = legacy_keyring()
            service = "JMFolio JMComic " + scope
            raw = vault.get_password(service, "login")
            if raw is None:
                return "missing"
            pair = _pair(raw)
        else:
            name = hashlib.sha256(key).hexdigest()[:32]
            old_file = self.folder / (".jm-login-" + name + ".enc")
            try:
                raw = read_bytes(old_file, MAX_FILE)
            except FileNotFoundError:
                if not remove_orphan:
                    return "orphan"
                _remove_old_key(old_key)
                return "cleaned"
            pair = _pair(decrypt(raw, key, LEGACY_HEADER, scope.encode("ascii")))

        current = self.read()
        if current is not None and current != pair:
            return "different"
        if current is None:
            self.save(*pair)
        if self.read() != pair:
            raise ValueError("Could not verify the copied JM login")
        try:
            if key is None:
                vault.delete_password(service, "login")
            else:
                old_file.unlink()
                _remove_old_key(old_key)
        except Exception:
            return "copied"
        return "moved"
