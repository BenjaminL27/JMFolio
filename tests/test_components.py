import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import components

SOURCE = ("INTERFACE = {interface}\nMISSING = ''\n{extra}\ndef version():\n    import jmcomic\n    return jmcomic.__version__\n"
          "def new_control():\n    return object()\n")


def component_zip(path, version="9.9.9", interface=1, extra=""):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("jm_source.py", SOURCE.format(interface=interface, extra=extra))
        archive.writestr("jmcomic/__init__.py", f"__version__ = {version!r}\n")
    return path


class ComponentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        # Whatever a test loads, the built-in interface is back afterwards.
        self.addCleanup(components.use, None)

    def test_the_newest_component_is_used_with_its_own_jmcomic(self):
        for version in ("9.9.9", "10.0.1", "9.10.0"):
            components.install(component_zip(self.folder / f"{version}.zip", version), {"version": version, "interface": 1},
                               self.folder)
        module, info = components.load(self.folder)
        self.assertEqual((module.version(), info["version"]), ("10.0.1", "10.0.1"))
        self.assertTrue(Path(module.__file__).is_relative_to(self.folder))

    def test_without_a_component_the_built_in_interface_is_used(self):
        module, info = components.load(self.folder)
        self.assertIsNone(info)
        self.assertFalse(Path(module.__file__).is_relative_to(self.folder))
        self.assertEqual(module.INTERFACE, components.INTERFACE)

    def test_a_component_for_another_interface_is_ignored(self):
        components.install(component_zip(self.folder / "c.zip", interface=2), {"version": "9.9.9", "interface": 2}, self.folder)
        self.assertEqual(components.installed(self.folder), [])

    def test_a_component_that_does_not_load_is_set_aside(self):
        components.install(component_zip(self.folder / "c.zip", extra="raise ImportError('broken')"),
                           {"version": "9.9.9", "interface": 1}, self.folder)
        module, info = components.load(self.folder)
        self.assertIsNone(info)
        self.assertTrue((components.base(self.folder) / "9.9.9.broken").is_dir())
        self.assertFalse(Path(module.__file__).is_relative_to(self.folder))

    def test_a_component_whose_jmcomic_does_not_load_is_set_aside(self):
        path = self.folder / "c.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("jm_source.py", SOURCE.format(interface=1, extra="").replace(
                "    import jmcomic\n    return jmcomic.__version__", "    return ''"))
            archive.writestr("jmcomic/__init__.py", "")
        components.install(path, {"version": "9.9.9", "interface": 1}, self.folder)
        module, info = components.load(self.folder)
        self.assertIsNone(info)
        self.assertTrue((components.base(self.folder) / "9.9.9.broken").is_dir())

    def test_a_package_reaching_outside_its_folder_is_refused(self):
        path = component_zip(self.folder / "c.zip")
        with zipfile.ZipFile(path, "a") as archive:
            archive.writestr("../escape.py", "")
        with self.assertRaises(components.ComponentError):
            components.install(path, {"version": "9.9.9", "interface": 1}, self.folder)
        self.assertFalse((self.folder / "escape.py").exists())
        self.assertEqual(components.installed(self.folder), [])

    def test_the_component_note_records_version_and_interface(self):
        target = components.install(component_zip(self.folder / "c.zip"), {"version": "9.9.9", "interface": 1}, self.folder)
        self.assertEqual(json.loads((target / "component.json").read_text()), {"version": "9.9.9", "interface": 1})


if __name__ == "__main__":
    unittest.main()
