"""Tests on made-up data. Run: python -m unittest"""

import unittest
from datetime import datetime, timedelta

from photo_organizer.organize import Item, build_plan, pick

START = datetime(2024, 3, 10, 12, 0)


def item(uuid, minutes=0, city=None, country="Portugal", **extra):
    return Item(
        uuid=uuid,
        date=START + timedelta(minutes=minutes),
        has_location=city is not None,
        country=country if city else None,
        city=city,
        **extra,
    )


def where(plan, uuid):
    for (folders, name), uuids in plan.items():
        if uuid in uuids:
            return "/".join(folders + (name,))
    return None


class BuildPlanTest(unittest.TestCase):
    def test_city_album(self):
        plan = build_plan([item("a", city="Lisbon")], min_size=1)
        self.assertEqual(where(plan, "a"), "Places/Portugal/Lisbon/2024 Lisbon")

    def test_one_album_for_the_whole_year(self):
        items = [item("a", city="Lisbon"), item("b", 60 * 24 * 90, city="Lisbon")]
        plan = build_plan(items, min_size=2)
        self.assertEqual(len(plan), 1)

    def test_small_group_goes_to_other(self):
        plan = build_plan([item("a", city="Sintra")])
        self.assertEqual(where(plan, "a"), "Places/Portugal/2024 Other Portugal")

    def test_guess_from_nearby_photo(self):
        plan = build_plan([item("a", city="Lisbon"), item("b", 60)], min_size=1)
        self.assertEqual(
            where(plan, "b"), "Places/Portugal/Lisbon/2024 Probably Lisbon"
        )

    def test_no_guess_when_far_apart_in_time(self):
        plan = build_plan([item("a", city="Lisbon"), item("b", 600)], min_size=1)
        self.assertEqual(where(plan, "b"), "No location/2024 No location")

    def test_no_guess_when_neighbours_disagree(self):
        items = [item("a", city="Lisbon"), item("b", 30), item("c", 60, city="Porto")]
        plan = build_plan(items, min_size=1)
        self.assertEqual(where(plan, "b"), "No location/2024 No location")

    def test_screenshot(self):
        plan = build_plan([item("a", city="Lisbon", screenshot=True)])
        self.assertEqual(where(plan, "a"), "Screenshots/2024 Screenshots")

    def test_location_without_place_name(self):
        plan = build_plan([Item(uuid="a", date=START, has_location=True)])
        self.assertEqual(where(plan, "a"), "Places/Unknown place/2024 Unknown place")

    def test_placed_photos_are_skipped_but_still_counted(self):
        items = [item("a", city="Lisbon", placed=True), item("b", 5, city="Lisbon")]
        plan = build_plan(items, min_size=2)
        self.assertIsNone(where(plan, "a"))
        self.assertEqual(where(plan, "b"), "Places/Portugal/Lisbon/2024 Lisbon")

    def test_pick_one_or_all(self):
        items = [item("a", city="Lisbon"), item("b", 5, city="Porto")]
        plan = build_plan(items, min_size=1)
        self.assertEqual(list(pick(plan, "2024 porto").values()), [["b"]])
        self.assertEqual(pick(plan, "all"), plan)
        self.assertEqual(pick(plan, "Porto"), {})


if __name__ == "__main__":
    unittest.main()
