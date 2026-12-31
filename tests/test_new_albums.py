"""Tests on made-up data. Run: python -m unittest"""

import unittest

from photo_organizer.marks import marked
from photo_organizer.new_albums import as_rows, compare, parse_preview, tidy, with_plan

PREVIEW = """NEW ALBUMS (name, number of items)


YOUR CURRENT ALBUMS (left as they are)

    Art  (1)
    Places/Germany/Munich/2024 Munich  (217)
    Screenshots/2025 Screenshots  (257)
"""


class ParseTests(unittest.TestCase):
    def test_reads_the_current_albums(self):
        self.assertEqual(
            parse_preview(PREVIEW),
            {"Art": 1, "Places/Germany/Munich/2024 Munich": 217, "Screenshots/2025 Screenshots": 257},
        )

    def test_ignores_the_new_albums_part(self):
        text = "NEW ALBUMS (name, number of items)\n\n    2027 Dundee  (9)\n\nYOUR CURRENT ALBUMS\n\n    Art  (1)\n"
        self.assertEqual(parse_preview(text), {"Art": 1})


class CompareTests(unittest.TestCase):
    def test_lists_new_albums_and_albums_that_grew(self):
        known = {"A": 5, "B": 10, "C": 3}
        current = {"A": 5, "B": 12, "C": 3, "XYZ": 17, "ABC": 19}
        new, grown = compare(known, current)
        self.assertEqual(new, [("ABC", 19), ("XYZ", 17)])
        self.assertEqual(grown, [("B", 10, 12)])

    def test_a_smaller_album_is_not_reported(self):
        self.assertEqual(compare({"A": 5}, {"A": 4}), ([], []))

    def test_helper_albums_are_ignored(self):
        self.assertEqual(compare({}, {"To delete": 7, "Uploaded": 9, "Real": 2}), ([("Real", 2)], []))


class TidyTests(unittest.TestCase):
    def test_trailing_spaces_do_not_make_an_album_look_new(self):
        known = parse_preview("YOUR CURRENT ALBUMS\n\n    Fashion and Photoshoots   (56)\n    Movie   (4)\n")
        current = tidy({"Fashion and Photoshoots ": 56, "Movie ": 4})
        self.assertEqual(compare(known, current), ([], []))


class PlanTests(unittest.TestCase):
    def test_planned_albums_count_as_new(self):
        plan = {(("Places", "Germany"), "2027 Hamburg"): ["a", "b", "c"]}
        current = with_plan({"Art": 1}, plan)
        new, grown = compare({"Art": 1}, current)
        self.assertEqual(new, [("Places/Germany/2027 Hamburg", 3)])
        self.assertEqual(grown, [])

    def test_photos_added_to_an_existing_album_count_as_growth(self):
        plan = {(("Places", "Germany"), "2025 Hamburg"): ["a", "b"]}
        current = with_plan({"Places/Germany/2025 Hamburg": 5}, plan)
        self.assertEqual(compare({"Places/Germany/2025 Hamburg": 5}, current), ([], [("Places/Germany/2025 Hamburg", 5, 7)]))


class MarkTests(unittest.TestCase):
    def test_a_finished_album_does_not_look_new_in_the_sheet(self):
        known = {"Places/Germany/Munich/2024 Munich": 217}
        current = tidy({"Places/Germany/Munich/" + marked("2024 Munich"): 217})
        self.assertEqual(compare(known, current), ([], []))


class RowsTests(unittest.TestCase):
    def test_rows_paste_into_album_status_items(self):
        self.assertEqual(as_rows([("XYZ", 17), ("ABC", 19)]), "XYZ\tTo do\t17\nABC\tTo do\t19")


if __name__ == "__main__":
    unittest.main()
