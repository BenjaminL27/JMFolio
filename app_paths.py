"""Where this copy of JMFolio runs from and what it may write next to itself. No UI code."""
from pathlib import Path
import sys

VERSION = "1.0.0"
RELEASES_URL = "https://github.com/BenjaminL27/JMFolio/releases"
FROZEN = bool(getattr(sys, "frozen", False))
POINTER_NAME = ".folio-library"


def resource_dir():
    """Read-only files shipped with the program, such as tessdata."""
    if FROZEN:
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def program_dir():
    """The folder the user handles as "the program".

    Source runs use the folder with folio.py. A packaged build uses the folder
    holding the executable, and on macOS the folder holding JMFolio.app, because
    nothing may be written inside the signed bundle.
    """
    if not FROZEN:
        return Path(__file__).resolve().parent
    executable = Path(sys.executable).resolve()
    if sys.platform == "darwin":
        for parent in executable.parents:
            if parent.suffix == ".app":
                return parent.parent
    return executable.parent


def pointer_file():
    """Where the last library is remembered, or None when nothing should be saved there.

    A macOS app placed directly in a shared Applications folder saves no pointer,
    so deleting the app leaves nothing behind in that folder.
    """
    folder = program_dir()
    if FROZEN and sys.platform == "darwin" and folder in (Path("/Applications"), Path.home() / "Applications"):
        return None
    return folder / POINTER_NAME
