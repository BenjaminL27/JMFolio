import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

import jm_source
# The exceptions of the jmcomic this jm_source was loaded with; other tests load components of their own.
jm_exception = jm_source.jm_exception
from library_files import pack_pages


class Album:
    """The parts of a jmcomic album that describe() reads."""
    album_id, name, authors, tags, works, actors = "123", " Title ", ["A"], ["t1", "t2"], ["W"], []
    page_count, pub_date, update_date, description = 38, "2026-01-02", "0", ""

    def __len__(self):
        return 2


class JmSourceTests(unittest.TestCase):
    def test_errors_become_kinds_jmfolio_can_explain(self):
        context = {}
        cases = ((jm_exception.MissingAlbumPhotoException("gone", context), jm_source.NotFound),
                 (jm_exception.DownloadCancelledException(), jm_source.Cancelled),
                 (jm_exception.PartialDownloadFailedException("half", context), jm_source.Incomplete),
                 (jm_exception.RequestRetryAllFailException("down", context), jm_source.Unreachable),
                 (ConnectionError("reset"), jm_source.Unreachable))
        for error, kind in cases:
            with self.subTest(error=type(error).__name__):
                self.assertIsInstance(jm_source.translate(error), kind)

    def test_details_are_plain_values(self):
        self.assertEqual(jm_source.describe(Album()), {
            "number": "123", "title": "Title", "authors": ["A"], "tags": ["t1", "t2"], "works": ["W"], "actors": [],
            "chapters": 2, "pages": 38, "published": "2026-01-02", "updated": "", "description": ""})

    def test_the_interface_has_a_version(self):
        self.assertIsInstance(jm_source.INTERFACE, int)
        self.assertTrue(jm_source.version())


class PackTests(unittest.TestCase):
    def test_the_same_pages_always_pack_to_the_same_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            pages = []
            for chapter, count in (("1", 2), ("2", 1), ("10", 1)):
                (root / chapter).mkdir()
                for page in range(1, count + 1):
                    path = root / chapter / f"{page:05d}.WEBP"
                    path.write_bytes(f"{chapter}-{page}".encode())
                    pages.append(path)
            first = pack_pages(pages, root / "a.zip")
            second = pack_pages(pages, root / "b.zip")
            self.assertEqual(hashlib.sha256(first.read_bytes()).digest(), hashlib.sha256(second.read_bytes()).digest())
            with zipfile.ZipFile(first) as archive:
                self.assertEqual(archive.namelist(), ["00001/000001.webp", "00001/000002.webp", "00002/000001.webp",
                                                      "00010/000001.webp"])
                self.assertEqual(archive.read("00002/000001.webp"), b"2-1")


if __name__ == "__main__":
    unittest.main()
