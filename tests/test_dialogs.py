import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import app_paths
import dialogs

SENTENCE = "JMFolio 会把漫画、封面、阅读进度和设置都放在这一个文件夹里，这个文件夹叫「书库」。"


class Font:
    """Stands in for a Tk font: a Chinese character is two units wide, any other character one."""

    def measure(self, text):
        return sum(2 if dialogs.wide(character) else 1 for character in text)


def lines(text, width):
    return dialogs.wrap(text, Font(), width).split("\n")


class WrapTests(unittest.TestCase):
    def test_chinese_wraps_between_characters_not_after_a_latin_word(self):
        wrapped = lines(SENTENCE, 40)
        widths = [Font().measure(line) for line in wrapped]
        self.assertTrue(all(width <= 40 for width in widths), wrapped)
        # Tk would end the first line after "JMFolio", at the only space.
        self.assertGreaterEqual(widths[0], 20, wrapped)
        self.assertEqual("".join(wrapped), SENTENCE)

    def test_a_short_paragraph_gets_even_lines(self):
        for width in (30, 40, 50, 60, 70):
            wrapped = lines(SENTENCE, width)
            widths = [Font().measure(line) for line in wrapped]
            with self.subTest(width=width):
                # No last line of a few characters on their own.
                self.assertGreaterEqual(min(widths), max(widths) - 8, wrapped)
        self.assertEqual(lines(SENTENCE, 200), [SENTENCE])

    def test_a_long_paragraph_fills_its_lines(self):
        wrapped = lines("这是一段很长的说明文字，" * 12, 40)
        self.assertGreater(len(wrapped), dialogs.BALANCED)
        self.assertTrue(all(Font().measure(line) >= 34 for line in wrapped[:-1]), wrapped)

    def test_punctuation_stays_off_the_start_and_the_end_of_lines(self):
        text = SENTENCE + "（已有的文件不会被改动），《标题》、「作者」和【标签】都在。"
        for width in range(10, 70):
            wrapped = lines(text, width)
            with self.subTest(width=width):
                self.assertTrue(all(line[0] not in dialogs.NO_LINE_START for line in wrapped[1:]), wrapped)
                self.assertTrue(all(line[-1] not in dialogs.NO_LINE_END for line in wrapped[:-1]), wrapped)
                self.assertEqual("".join(wrapped), text)

    def test_latin_words_stay_whole(self):
        text = "打开 Recently Deleted 文件夹里的 catalog.sqlite 文件，或用 Library → Switch library… 更换"
        for width in range(16, 50):
            wrapped = lines(text, width)
            with self.subTest(width=width):
                for word in ("Recently", "Deleted", "catalog.sqlite", "Library", "Switch", "library…"):
                    self.assertTrue(any(word in line for line in wrapped), (word, wrapped))

    def test_text_without_chinese_is_left_to_tk(self):
        text = "A plain English sentence that is much longer than the width."
        self.assertEqual(dialogs.wrap(text, Font(), 10), text)

    def test_paragraphs_are_kept(self):
        self.assertEqual(lines("第一段文字\n\n第二段文字比较长一些", 12), ["第一段文字", "", "第二段文字", "比较长一些"])


class PathTests(unittest.TestCase):
    def test_a_path_breaks_after_folder_names(self):
        path = r"C:\Users\someone\AppData\Local\Programs\JMFolio\Data"
        wrapped = dialogs.wrap_path(path, Font(), 30).split("\n")
        self.assertEqual("".join(wrapped), path)
        self.assertTrue(all(Font().measure(line) <= 30 for line in wrapped), wrapped)
        self.assertTrue(all(line.endswith("\\") for line in wrapped[:-1]), wrapped)
        self.assertEqual(dialogs.wrap_path("/home/someone/Apps/JMFolio/Data", Font(), 100), "/home/someone/Apps/JMFolio/Data")

    def test_a_name_longer_than_a_line_is_cut(self):
        path = "D:\\" + "x" * 50 + "\\Data"
        wrapped = dialogs.wrap_path(path, Font(), 20).split("\n")
        self.assertEqual("".join(wrapped), path)
        self.assertTrue(all(Font().measure(line) <= 20 for line in wrapped), wrapped)


class SizeTests(unittest.TestCase):
    def test_sizes_use_the_unit_that_fits(self):
        cases = ((512, "0 KB"), (3 * 1024, "3 KB"), (5 * 1024 ** 2, "5.0 MB"), (int(1.5 * 1024 ** 3), "1.5 GB"),
                 (250 * 1024 ** 3, "250 GB"), (3 * 1024 ** 4, "3.0 TB"), (5000 * 1024 ** 4, "5000 TB"))
        for count, text in cases:
            with self.subTest(count=count):
                self.assertEqual(dialogs.size_text(count), text)


class DefaultLibraryTests(unittest.TestCase):
    def test_the_default_library_is_with_the_program_except_on_macos(self):
        for platform in ("win32", "linux"):
            with self.subTest(platform=platform), patch.object(sys, "platform", platform):
                self.assertEqual(app_paths.default_library(), app_paths.program_dir() / "Data")
        with patch.object(sys, "platform", "darwin"):
            self.assertEqual(app_paths.default_library(), Path.home() / "Documents" / "JMFolio")


if __name__ == "__main__":
    unittest.main()
