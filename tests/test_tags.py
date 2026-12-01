import unittest

from tags import split_tags, tag_key, tag_spans


class TagTests(unittest.TestCase):
    def test_a_field_splits_at_every_separator(self):
        self.assertEqual(list(split_tags("a, b；c|d").values()), ["a", "b", "c", "d"])
        self.assertEqual(list(split_tags("纯爱、姐姐，中文;全彩｜短篇/单行本／连载\n汉化").values()),
                         ["纯爱", "姐姐", "中文", "全彩", "短篇", "单行本", "连载", "汉化"])

    def test_spaces_inside_a_tag_stay_and_around_it_go(self):
        self.assertEqual(split_tags("  Full   Color ,  big  breasts "), {"full color": "Full Color", "big breasts": "big breasts"})

    def test_case_and_width_do_not_make_another_tag(self):
        self.assertEqual(tag_key("Full Color"), tag_key("ｆｕｌｌ　ｃｏｌｏｒ"))
        self.assertEqual(tag_key("ＮＴＲ"), "ntr")
        # The first spelling is the one shown.
        self.assertEqual(split_tags("Full Color、full color、FULL COLOR、ntr"), {"full color": "Full Color", "ntr": "ntr"})

    def test_nothing_gives_no_tags(self):
        for text in ("", None, "  ", "、，,;", "\n"):
            with self.subTest(text=text):
                self.assertEqual(split_tags(text), {})

    def test_spans_point_at_the_tags_in_the_text(self):
        text = " 纯爱 、 Full Color,纯爱；x"
        self.assertEqual([(text[start:end], key) for start, end, key in tag_spans(text)],
                         [("纯爱", "纯爱"), ("Full Color", "full color"), ("x", "x")])

    def test_other_values_are_read_as_text(self):
        self.assertEqual(split_tags(2024), {"2024": "2024"})


if __name__ == "__main__":
    unittest.main()
