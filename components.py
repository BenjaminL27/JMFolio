"""JM components: jm_source and the jmcomic code it was checked with, updatable without a new JMFolio.

A component lives in components/jm/<version>/ in the program folder (on macOS next to JMFolio.app):
jm_source.py, the jmcomic package and component.json, {"version", "interface"}. JMFolio uses the newest
component whose interface it knows; without one it uses the copy it was built with. Native libraries
such as curl_cffi always come from the program, so a component is plain Python. A component that fails
to load is renamed *.broken and not tried again. This module has no user interface.
"""
import importlib
import importlib.abc
import importlib.machinery
import json
import os
from pathlib import Path
import shutil
import sys
import zipfile

from app_paths import program_dir

# The jm_source interface this JMFolio was built for.
INTERFACE = 1
NAMES = ("jm_source", "jmcomic")


class ComponentError(Exception):
    """A component could not be installed or loaded."""


def base(folder=None):
    return Path(folder or program_dir()) / "components" / "jm"


def numbers(version):
    parts = []
    for part in str(version).replace("-", ".").split("."):
        if not part.isdigit():
            break
        parts.append(int(part))
    return tuple(parts)


def installed(folder=None):
    """The usable components, newest first, as (info, folder)."""
    found = []
    try:
        entries = list(base(folder).iterdir())
    except OSError:
        return []
    for entry in entries:
        if entry.suffix == ".broken" or not entry.is_dir():
            continue
        try:
            info = json.loads((entry / "component.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(info, dict) and info.get("interface") == INTERFACE and (entry / "jm_source.py").is_file():
            found.append((info, entry))
    found.sort(key=lambda item: numbers(item[0].get("version")), reverse=True)
    return found


class Finder(importlib.abc.MetaPathFinder):
    """Loads jm_source and jmcomic from one component folder, ahead of the copies built into JMFolio."""

    def __init__(self, folder):
        self.folder = str(folder)

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] not in NAMES:
            return None
        return importlib.machinery.PathFinder.find_spec(name, path if "." in name else [self.folder])


def forget_modules():
    for name in list(sys.modules):
        if name.split(".")[0] in NAMES:
            del sys.modules[name]


def use(component_folder):
    """Load jm_source from component_folder, or the built-in copy when it is None. Returns the module."""
    sys.meta_path[:] = [finder for finder in sys.meta_path if not isinstance(finder, Finder)]
    forget_modules()
    importlib.invalidate_caches()
    if component_folder is not None:
        sys.meta_path.insert(0, Finder(component_folder))
    module = importlib.import_module("jm_source")
    if module.INTERFACE != INTERFACE:
        raise ComponentError(f"interface {module.INTERFACE}, expected {INTERFACE}")
    # A component must bring a jmcomic that loads; the built-in copy may lack it in a source run.
    if component_folder is not None and not module.version():
        raise ComponentError(f"jmcomic did not load: {module.MISSING}")
    module.new_control()
    return module


def load(folder=None):
    """jm_source from the newest working component, or the built-in one. Returns (module, component info or None)."""
    for info, component in installed(folder):
        try:
            return use(component), info
        except Exception:
            # A component that does not load is set aside for good.
            try:
                component.rename(component.with_name(component.name + ".broken"))
            except OSError:
                pass
    return use(None), None


def install(package, info, folder=None):
    """Unpack a downloaded component ZIP into components/jm/<version>/ and return that folder."""
    version = str(info.get("version", ""))
    if not numbers(version) or os.path.basename(version) != version:
        raise ComponentError(f"bad version {version!r}")
    target = base(folder) / version
    staging = base(folder) / (version + ".new")
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    try:
        with zipfile.ZipFile(package) as archive:
            for member in archive.namelist():
                if member.startswith(("/", "\\")) or ".." in Path(member).parts or ":" in member:
                    raise ComponentError(f"unsafe path {member!r}")
            archive.extractall(staging)
        if not (staging / "jm_source.py").is_file() or not (staging / "jmcomic").is_dir():
            raise ComponentError("not a JM component")
        (staging / "component.json").write_text(json.dumps({"version": version, "interface": info.get("interface")}),
                                                encoding="utf-8")
        shutil.rmtree(target, ignore_errors=True)
        os.replace(staging, target)
    except (OSError, zipfile.BadZipFile) as error:
        raise ComponentError(str(error)) from error
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return target


def make(jmcomic_folder, jm_source_file, target):
    """Pack a component ZIP from a jmcomic package folder and jm_source.py. Used by maintainers."""
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(jm_source_file, "jm_source.py")
        for path in sorted(Path(jmcomic_folder).rglob("*.py")):
            archive.write(path, "jmcomic/" + path.relative_to(jmcomic_folder).as_posix())
    return target
