"""Find, lock and open a JMFolio library folder. This module has no user interface."""
from contextlib import closing, ExitStack
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile

CATALOG = "catalog.sqlite"
LOCK = ".jmfolio-lock"
# Only JMFolio writes here, so the whole folder can be emptied when the library opens.
TEMP = ".jmfolio-temp"
SCHEMA = """
CREATE TABLE books(id TEXT PRIMARY KEY, meta TEXT NOT NULL DEFAULT '{}', cover TEXT);
CREATE TABLE editions(id TEXT, hash TEXT, path TEXT, pages TEXT, position INTEGER DEFAULT 0, PRIMARY KEY(id,hash));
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


def write_pointer(file, folder, legacy=None):
    """Remember the library, then retire the legacy pointer actually used to open it."""
    file, folder = Path(file), Path(folder)
    try:
        if read_pointer(file) != folder:
            with ExitStack() as cleanup:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=file.parent,
                                                 prefix=".folio-library-", delete=False) as out:
                    pending = Path(out.name)
                    cleanup.callback(pending.unlink, missing_ok=True)
                    out.write(str(folder))
                pending.replace(file)
    except OSError:
        return False
    if legacy is not None and legacy != file and read_pointer(legacy) == folder:
        try:
            legacy.unlink()
        except OSError:
            pass
    return True


def is_library(folder):
    try:
        return (Path(folder) / CATALOG).is_file()
    except OSError:
        return False


def validate_schema(db):
    for table, required, key in (
        ("books", {"id", "meta", "cover"}, {"id": 1}),
        ("editions", {"id", "hash", "path", "pages", "position"}, {"id": 1, "hash": 2}),
    ):
        columns = {row[1]: row[5] for row in db.execute(f"PRAGMA main.table_info({table})")}
        primary_key = {name: order for name, order in columns.items() if order}
        if not required.issubset(columns) or primary_key != key:
            raise LibraryError("This catalog.sqlite does not have the JMFolio library structure.")


def check_catalog(folder):
    """Identify a library before creating a lock file or allowing SQLite to recover it."""
    path = (Path(folder) / CATALOG).absolute()
    with path.open("rb") as source:
        source.seek(18)  # SQLite's file-format read/write versions are 2 for WAL.
        uses_wal = source.read(2) == b"\x02\x02"
    if not os.access(path, os.W_OK):
        raise LibraryError("The library catalog is read-only.")
    journal = path.with_name(CATALOG + "-journal")
    with ExitStack() as stack:
        mode = "ro"
        if journal.exists() or uses_wal:
            # Recovery and WAL sidecars may write even for a schema query. Inspect a
            # disposable snapshot; open_catalog validates the original again under lock.
            copy_dir = Path(stack.enter_context(tempfile.TemporaryDirectory(
                dir=Path(__file__).resolve().parent, prefix=".jmfolio-check-")))
            shutil.copyfile(path, copy_dir / CATALOG)
            for sidecar in (journal, path.with_name(CATALOG + "-wal")):
                if sidecar.is_file():
                    shutil.copyfile(sidecar, copy_dir / sidecar.name)
            path, mode = copy_dir / CATALOG, "rw"
        with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True)) as db:
            validate_schema(db)


def open_catalog(folder, create=False):
    """Open the original under the library lock. Only an explicit create can add tables."""
    folder = Path(folder)
    path = (folder / CATALOG).absolute()
    with ExitStack() as rollback:
        if create:
            path.touch(exist_ok=False)
            rollback.callback(path.unlink, missing_ok=True)
        db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=15)
        rollback.callback(db.close)
        db.execute("PRAGMA temp_store=MEMORY")
        if create:
            db.executescript("BEGIN;\n" + SCHEMA + "COMMIT;")
        else:
            validate_schema(db)
        for name in ("Inbox", "Books"):
            directory = folder / name
            if not directory.is_dir():
                directory.mkdir()
                rollback.callback(directory.rmdir)
        rollback.pop_all()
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
