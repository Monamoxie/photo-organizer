"""Tests on made-up data. Run: python -m unittest"""

import unittest

from photo_organizer.audit import audit, from_report, normal


class NormalTests(unittest.TestCase):
    def test_ignores_case_and_copy_marker(self):
        self.assertEqual(normal("IMG_0001 (1).HEIC"), "img_0001.heic")
        self.assertEqual(normal("img_0001.heic"), "img_0001.heic")


class AuditTests(unittest.TestCase):
    def test_splits_kept_from_gone(self):
        expected = {"a": "IMG_1.HEIC", "b": "IMG_2.HEIC", "c": "IMG_3.MOV"}
        kept, gone, unsure = audit(expected, ["IMG_1.HEIC", "img_3.mov"])
        self.assertEqual((sorted(kept), gone, unsure), (["a", "c"], ["b"], []))

    def test_everything_kept(self):
        kept, gone, unsure = audit({"a": "X.JPG"}, ["X.JPG"])
        self.assertEqual((kept, gone, unsure), (["a"], [], []))

    def test_same_name_twice_all_present(self):
        expected = {"a": "IMG_1.JPG", "b": "IMG_1.JPG"}
        kept, gone, unsure = audit(expected, ["IMG_1.JPG", "IMG_1 (1).JPG"])
        self.assertEqual((sorted(kept), gone, unsure), (["a", "b"], [], []))

    def test_same_name_twice_none_present(self):
        kept, gone, unsure = audit({"a": "IMG_1.JPG", "b": "IMG_1.JPG"}, [])
        self.assertEqual((kept, sorted(gone), unsure), ([], ["a", "b"], []))

    def test_same_name_twice_one_present_is_left_alone(self):
        kept, gone, unsure = audit({"a": "IMG_1.JPG", "b": "IMG_1.JPG"}, ["IMG_1.JPG"])
        self.assertEqual((kept, gone, sorted(unsure)), ([], [], ["a", "b"]))

    def test_a_photo_with_no_known_name_is_never_called_gone(self):
        kept, gone, unsure = audit({"a": None}, [])
        self.assertEqual((kept, gone, unsure), ([], [], ["a"]))


class ReportTests(unittest.TestCase):
    def test_reads_the_exported_names_from_the_report(self):
        report = [
            {"uuid": "a", "filename": "/Users/x/To upload/Album/IMG_1.HEIC", "exported": True, "error": None},
            {"uuid": "b", "filename": "/Users/x/To upload/Album/IMG_2.MOV", "exported": False, "skipped": True, "error": None},
            {"uuid": "c", "filename": "/Users/x/To upload/Album/IMG_3.JPG", "exported": False, "skipped": False, "error": "failed"},
            {"uuid": "d", "filename": None, "exported": True},
        ]
        self.assertEqual(from_report(report), {"a": "IMG_1.HEIC", "b": "IMG_2.MOV"})


if __name__ == "__main__":
    unittest.main()
