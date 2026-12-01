import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from library_store import CATALOG, TEMP, LibraryError, check_catalog, open_catalog, read_pointer, write_pointer


class LibraryStoreTests(unittest.TestCase):
    def test_only_a_successfully_migrated_pointer_is_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pointer, legacy = root / "local", root / "legacy"
            a, b = root / "A", root / "B"
            legacy.write_text(str(a), encoding="utf-8")
            write_pointer(pointer, b)
            self.assertEqual(read_pointer(legacy), a)
            with patch.object(Path, "replace", side_effect=PermissionError):
                self.assertFalse(write_pointer(pointer, a, legacy))
            self.assertEqual((read_pointer(pointer), read_pointer(legacy)), (b, a))
            self.assertTrue(write_pointer(pointer, a, legacy))
            self.assertFalse(legacy.exists())

    def test_temp_name_conflict_preserves_the_file_and_rolls_back_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            conflict = Path(folder) / TEMP
            conflict.write_bytes(b"keep me")
            with self.assertRaises(LibraryError):
                open_catalog(folder, create=True, initialize_temp=True)
            self.assertEqual(list(conflict.parent.iterdir()), [conflict])
            self.assertEqual(conflict.read_bytes(), b"keep me")

    def test_foreign_catalogs_are_untouched(self):
        for schema in ("", "CREATE TABLE books(title TEXT)",
                       "CREATE TABLE books(id TEXT, meta TEXT, cover TEXT)"):
            with self.subTest(schema=schema), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / CATALOG
                with closing(sqlite3.connect(path)) as db:
                    db.executescript(schema)
                original = path.read_bytes()
                with self.assertRaises(LibraryError):
                    check_catalog(folder)
                self.assertEqual(list(path.parent.iterdir()), [path])
                self.assertEqual(path.read_bytes(), original)

    def test_interrupted_transaction_is_recovered_only_on_open(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / CATALOG
            journal = path.with_name(CATALOG + "-journal")
            with closing(open_catalog(folder, create=True)) as db, db:
                db.executemany("INSERT INTO books(id,meta) VALUES(?,?)",
                               ((str(i), "a" * 800) for i in range(500)))
            # Dirty more pages than SQLite's cache, then end the writer without a commit.
            write_and_exit = """
import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("PRAGMA cache_size=5")
db.execute("UPDATE books SET meta=?", ("b" * 800,))
os._exit(7)
"""
            self.assertEqual(subprocess.run([sys.executable, "-B", "-c", write_and_exit, str(path)]).returncode, 7)
            before = path.read_bytes(), journal.read_bytes()
            check_catalog(folder)
            self.assertEqual((path.read_bytes(), journal.read_bytes()), before)
            with closing(open_catalog(folder)) as db:
                self.assertEqual(db.execute("SELECT meta FROM books LIMIT 1").fetchone(), ("a" * 800,))
            self.assertFalse(journal.exists())
