"""Find and open a JMFolio library folder. This module has no user interface."""
import os
from pathlib import Path
import sqlite3

CATALOG = "catalog.sqlite"
SCHEMA = """
CREATE TABLE IF NOT EXISTS books(id TEXT PRIMARY KEY, meta TEXT NOT NULL DEFAULT '{}', cover TEXT);
CREATE TABLE IF NOT EXISTS editions(id TEXT, hash TEXT, path TEXT, pages TEXT, position INTEGER DEFAULT 0, PRIMARY KEY(id,hash));
"""


class LibraryError(Exception):
    """The folder cannot be used as a JMFolio library."""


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


def open_catalog(folder, create=False):
    """Open the catalog of an existing library, or create a library in the folder.

    Nothing in an existing library changes until its catalog has been read
    successfully and is known to belong to JMFolio.
    """
    folder = Path(folder)
    path = folder / CATALOG
    if not create:
        if not path.is_file():
            raise LibraryError("The library catalog is missing.")
        if not os.access(path, os.W_OK):
            raise LibraryError("The library catalog is read-only.")
    db = sqlite3.connect(path, timeout=15)
    try:
        tables = {name for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables and not tables & {"books", "editions"}:
            raise LibraryError("This catalog.sqlite was not created by JMFolio.")
        db.execute("PRAGMA temp_store=MEMORY")
        db.executescript(SCHEMA)
        for name in ("Inbox", "Books"):
            (folder / name).mkdir(exist_ok=True)
    except BaseException:
        db.close()
        raise
    return db
