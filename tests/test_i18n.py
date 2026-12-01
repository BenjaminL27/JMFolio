import os
import unittest
from unittest.mock import patch

import i18n


class LanguageTests(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("en")

    def test_missing_translation_falls_back_to_english(self):
        i18n.set_language("zh")
        self.assertEqual(i18n.tr("Not translated {count}", count=3), "Not translated 3")

    def test_unknown_language_means_english(self):
        i18n.set_language("fr")
        self.assertEqual(i18n.language, "en")

    def test_field_names_follow_the_language(self):
        self.assertEqual(i18n.field_name("JM number"), "JM number")
        i18n.set_language("zh")
        self.assertEqual(i18n.field_name("JM number"), "JM号")
        self.assertEqual(i18n.field_name("Unknown field"), "Unknown field")

    def test_environment_override(self):
        for value in ("zh", "en"):
            with patch.dict(os.environ, {"JMFOLIO_LANG": value}):
                self.assertEqual(i18n.system_language(), value)

    def test_locale_variables_on_linux(self):
        cases = ({"LANG": "zh_CN.UTF-8"}, {"LANGUAGE": "zh_TW:en"}, {"LANG": "en_US.UTF-8"},
                 {"LANG": "C.UTF-8"}, {})
        expected = ("zh", "zh", "en", "en", "en")
        names = ("JMFOLIO_LANG", "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
        for variables, language in zip(cases, expected):
            with self.subTest(variables=variables), patch.object(i18n.sys, "platform", "linux"), \
                    patch.dict(os.environ, {name: "" for name in names}):
                os.environ.update(variables)
                self.assertEqual(i18n.system_language(), language)


if __name__ == "__main__":
    unittest.main()
