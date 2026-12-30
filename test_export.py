"""Tests on made-up data. Run: python -m unittest"""

import unittest

from export_album import find, folder_name, not_yet_uploaded, web_copy_name

LABELS = [
    "Dundee",
    "Places/United Kingdom/Dundee/2025 Dundee",
    "Places/United Kingdom/Dundee/2026 Dundee",
    "Places/Germany/Munich/2024 Munich",
    "Screenshots/2025 Screenshots",
]


class FindTests(unittest.TestCase):
    def test_exact_name_wins_over_longer_matches(self):
        self.assertEqual(find(LABELS, "Dundee"), ["Dundee"])

    def test_full_path_is_exact(self):
        self.assertEqual(find(LABELS, "places/germany/munich/2024 munich"), ["Places/Germany/Munich/2024 Munich"])

    def test_last_part_of_the_name_matches(self):
        self.assertEqual(find(LABELS, "2025 Screenshots"), ["Screenshots/2025 Screenshots"])

    def test_part_of_a_name_can_match_several(self):
        self.assertEqual(len(find(LABELS, "2025")), 2)

    def test_empty_or_unknown_matches_nothing(self):
        self.assertEqual(find(LABELS, "  "), [])
        self.assertEqual(find(LABELS, "Paris"), [])


class UploadedTests(unittest.TestCase):
    def test_leaves_out_what_is_already_in_the_app(self):
        self.assertEqual(not_yet_uploaded(["a", "b", "c"], {"b"}), ["a", "c"])

    def test_nothing_uploaded_keeps_everything_in_order(self):
        self.assertEqual(not_yet_uploaded(["c", "a"], set()), ["c", "a"])


class FolderTests(unittest.TestCase):
    def test_uses_only_the_album_name(self):
        self.assertEqual(folder_name("Places/Germany/Munich/2024 Munich"), "2024 Munich")

    def test_removes_colons(self):
        self.assertEqual(folder_name("Trip: day 1"), "Trip- day 1")


class WebCopyTests(unittest.TestCase):
    def test_videos_get_a_web_copy_name(self):
        self.assertEqual(web_copy_name("IMG_8334.MOV"), "IMG_8334.web.mp4")
        self.assertEqual(web_copy_name("clip.mp4"), "clip.web.mp4")

    def test_photos_and_existing_web_copies_do_not(self):
        self.assertIsNone(web_copy_name("IMG_1.HEIC"))
        self.assertIsNone(web_copy_name("IMG_8334.web.mp4"))


if __name__ == "__main__":
    unittest.main()
