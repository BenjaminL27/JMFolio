"""Remember a JM login in an encrypted library file, with a separate key for each local user and library."""
import hashlib
import json
import os
from pathlib import Path
import sys

from library_store import atomic

FORMAT = b"JMFolio-JMLogin/1\n"
NONCE_SIZE = 12
TAG_SIZE = 16
MAX_FILE = 64 * 1024


def key_directory():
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


def _legacy_keyring():
    """Used only when the user asks to move the entry saved by a previous build."""
    from keyring.core import load_keyring
    if sys.platform == "win32":
        return load_keyring("keyring.backends.Windows.WinVaultKeyring")
    if sys.platform == "darwin":
        return load_keyring("keyring.backends.macOS.Keyring")
    return load_keyring("keyring.backends.SecretService.Keyring")


class JMLoginCredentials:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        name = os.fsencode(os.path.normcase(str(self.folder)))
        self.scope = hashlib.sha256(name).hexdigest()
        self.key_file = key_directory() / (self.scope + ".key")

    def _key(self, *, create=False):
        if self.key_file.resolve().is_relative_to(self.folder):
            raise ValueError("The private key directory must be outside the library")
        try:
            with self.key_file.open("rb") as stream:
                key = stream.read(33)
        except FileNotFoundError:
            if not create:
                return None
        else:
            if len(key) == 32:
                return key
            if not create:
                raise ValueError("Invalid local JM login key")
        # Saves and forgets use the open library's exclusive lock. Other libraries have separate keys.
        self.key_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        key = os.urandom(32)
        atomic(self.key_file, key)
        return key

    def _file(self, key):
        # Two devices using the same library folder must not overwrite each other's login.
        identifier = hashlib.sha256(key).hexdigest()[:32]
        return self.folder / (".jm-login-" + identifier + ".enc")

    def _cipher(self, key, nonce):
        from Crypto.Cipher import AES
        cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_SIZE)
        cipher.update(FORMAT + self.scope.encode("ascii"))
        return cipher

    def read(self):
        key = self._key()
        if key is None:
            return None
        try:
            with self._file(key).open("rb") as stream:
                raw = stream.read(MAX_FILE + 1)
        except FileNotFoundError:
            return None
        start = len(FORMAT)
        tag = start + NONCE_SIZE
        body = tag + TAG_SIZE
        if not raw.startswith(FORMAT) or not body < len(raw) <= MAX_FILE:
            raise ValueError("Invalid encrypted JM login file")
        clear = self._cipher(key, raw[start:tag]).decrypt_and_verify(raw[body:], raw[tag:body])
        return _pair(clear)

    def save(self, account, password):
        clear = json.dumps([account, password], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(FORMAT) + NONCE_SIZE + TAG_SIZE + len(clear) > MAX_FILE:
            raise ValueError("JM login is too long")
        key = self._key(create=True)
        nonce = os.urandom(NONCE_SIZE)
        ciphertext, tag = self._cipher(key, nonce).encrypt_and_digest(clear)
        atomic(self._file(key), FORMAT + nonce + tag + ciphertext)

    def forget(self):
        key = self._key()
        if key is not None:
            self._file(key).unlink(missing_ok=True)
            self.key_file.unlink(missing_ok=True)

    def migrate_legacy(self):
        """Move only this library's previous entry after verifying the encrypted copy on disk."""
        vault = _legacy_keyring()
        service = "JMFolio JMComic " + self.scope
        raw = vault.get_password(service, "login")
        if raw is None:
            return "missing"
        pair = _pair(raw)
        self.save(*pair)
        if self.read() != pair:
            raise ValueError("Could not verify the copied JM login")
        try:
            vault.delete_password(service, "login")
        except Exception:
            return "copied"
        return "moved"
