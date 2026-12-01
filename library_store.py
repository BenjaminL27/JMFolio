"""Find, lock and open a JMFolio library folder. This module has no user interface."""
import os
from pathlib import Path
import shutil
import sqlite3

CATALOG = "catalog.sqlite"
LOCK = ".jmfolio-lock"
# Only JMFolio writes here, so the whole folder can be emptied when the library opens.
TEMP = ".jmfolio-temp"
SCHEMA = """
CREATE TABLE IF NOT EXISTS books(id TEXT PRIMARY KEY, meta TEXT NOT NULL DEFAULT '{}', cover TEXT);
CREATE TABLE IF NOT EXISTS editions(id TEXT, hash TEXT, path TEXT, pages TEXT, position INTEGER DEFAULT 0, PRIMARY KEY(id,hash));
"""


class LibraryError(Exception):
    """The folder cannot be used as a JMFolio library."""


class LibraryInUse(LibraryError):
    """Another JMFolio window has the library open."""


def read_pointer(file):
    """Return the absolute library path saved in a pointer file, or None."""
    try:
        text = Path(file).read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeError):
        return None
    if not text:
        return None
    path = Path(text)
    return path if path.is_absolute() else None


def write_pointer(file, folder):
    """Save the library path. Return False when the pointer file cannot be written."""
    try:
        Path(file).write_text(str(folder), encoding="utf-8")
    except OSError:
        return False
    return True


def is_library(folder):
    try:
        return (Path(folder) / CATALOG).is_file()
    except OSError:
        return False


def check_catalog(folder):
    """Raise LibraryError unless the folder holds a writable JMFolio catalog. Changes nothing."""
    path = Path(folder) / CATALOG
    if not path.is_file():
        raise LibraryError("The library catalog is missing.")
    if not os.access(path, os.W_OK):
        raise LibraryError("The library catalog is read-only.")
    db = sqlite3.connect(path, timeout=15)
    try:
        tables = {name for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        db.close()
    if tables and not tables & {"books", "editions"}:
        raise LibraryError("This catalog.sqlite was not created by JMFolio.")


def open_catalog(folder, create=False):
    """Open the catalog of an existing library, or create a library in the folder."""
    folder = Path(folder)
    if not create:
        check_catalog(folder)
    db = sqlite3.connect(folder / CATALOG, timeout=15)
    try:
        db.execute("PRAGMA temp_store=MEMORY")
        db.executescript(SCHEMA)
        for name in ("Inbox", "Books"):
            (folder / name).mkdir(exist_ok=True)
    except BaseException:
        db.close()
        raise
    return db


def prepare_temp(folder):
    """Empty the library's temp folder and return it. Call only while holding the library lock."""
    temp = Path(folder) / TEMP
    if temp.is_file() or temp.is_symlink():
        temp.unlink()
    else:
        shutil.rmtree(temp, ignore_errors=True)
    temp.mkdir(exist_ok=True)
    return temp


class LibraryLock:
    """Exclusive use of a library while one JMFolio window has it open.

    The operating system holds the lock and releases it when the process
    exits or crashes, so a lock file left behind never blocks the library.
    """

    def __init__(self, folder):
        self.path = Path(folder) / LOCK
        self.handle = None

    def acquire(self):
        try:
            handle = open(self.path, "a+b")
        except OSError as error:
            raise LibraryError(f"JMFolio cannot write to this folder ({error.strerror or error}).") from error
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (PermissionError, BlockingIOError) as error:
            handle.close()
            raise LibraryInUse("This library is already open in another JMFolio window.") from error
        except BaseException:
            handle.close()
            raise
        self.handle = handle

    def release(self):
        handle, self.handle = self.handle, None
        if handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            handle.close()
