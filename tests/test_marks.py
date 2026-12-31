"""Tests on made-up data. Run: python -m unittest"""

import unittest

from photo_organizer.export import find, folder_name
from photo_organizer.marks import MARK, is_marked, marked, strip_mark


class MarkTests(unittest.TestCase):
    def test_adds_the_tick_once(self):
        self.assertEqual(marked("2025 Hamburg"), f"{MARK} 2025 Hamburg")
        self.assertEqual(marked(f"{MARK} 2025 Hamburg"), f"{MARK} 2025 Hamburg")
        self.assertTrue(is_marked(f"{MARK} x"))
        self.assertFalse(is_marked("x"))

    def test_strips_only_the_album_name(self):
        self.assertEqual(strip_mark(f"Places/Germany/{MARK} 2025 Hamburg"), "Places/Germany/2025 Hamburg")
        self.assertEqual(strip_mark(f"{MARK} Art"), "Art")
        self.assertEqual(strip_mark("Places/Germany/2025 Hamburg"), "Places/Germany/2025 Hamburg")

    def test_a_finished_album_is_still_found_by_its_plain_name(self):
        labels = [f"Places/Germany/{MARK} 2025 Hamburg", "Art"]
        self.assertEqual(find(labels, "2025 Hamburg"), [labels[0]])
        self.assertEqual(find(labels, "Places/Germany/2025 Hamburg"), [labels[0]])

    def test_the_export_folder_has_no_tick(self):
        self.assertEqual(folder_name(f"Places/Germany/{MARK} 2025 Hamburg"), "2025 Hamburg")


if __name__ == "__main__":
    unittest.main()
