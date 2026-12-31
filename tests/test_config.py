import copy
import json
import os
import tempfile
import unittest
from datetime import datetime

from photo_organizer import __main__ as cli
from photo_organizer import config
from photo_organizer.organize import CONFIG, Item, build_plan


class MergeTests(unittest.TestCase):
    def test_a_partial_override_keeps_the_other_defaults(self):
        merged = config.merge(config.DEFAULTS, {"review": {"seconds": 10}, "min_items_per_city": 2})
        self.assertEqual(merged["review"], {"seconds": 10, "similar": 16})
        self.assertEqual(merged["min_items_per_city"], 2)
        self.assertEqual(merged["folders"], config.DEFAULTS["folders"])

    def test_defaults_are_not_changed_by_a_merge(self):
        before = copy.deepcopy(config.DEFAULTS)
        config.merge(config.DEFAULTS, {"folders": {"places": "Trips"}})
        self.assertEqual(config.DEFAULTS, before)

    def test_load_reads_the_file_named_in_the_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "c.json")
            with open(path, "w") as f:
                json.dump({"done_mark": "OK"}, f)
            old = os.environ["PHOTO_ORGANIZER_CONFIG"]
            os.environ["PHOTO_ORGANIZER_CONFIG"] = path
            try:
                self.assertEqual(config.load()["done_mark"], "OK")
            finally:
                os.environ["PHOTO_ORGANIZER_CONFIG"] = old

    def test_invalid_json_is_reported_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "c.json")
            with open(path, "w") as f:
                f.write("{oops")
            old = os.environ["PHOTO_ORGANIZER_CONFIG"]
            os.environ["PHOTO_ORGANIZER_CONFIG"] = path
            try:
                with self.assertRaises(SystemExit):
                    config.load()
            finally:
                os.environ["PHOTO_ORGANIZER_CONFIG"] = old


class AlbumNameTests(unittest.TestCase):
    def test_album_names_follow_the_templates(self):
        cfg = config.merge(CONFIG, {"album_names": {"city": "{city} {year}"}, "min_items_per_city": 1})
        item = Item("a", datetime(2025, 5, 1), True, "Germany", "Munich")
        self.assertEqual(list(build_plan([item], cfg=cfg)), [(("Places", "Germany", "Munich"), "Munich 2025")])


class CliTests(unittest.TestCase):
    def test_help_lists_every_command(self):
        for name in cli.COMMANDS:
            self.assertIn(name, cli.usage())

    def test_an_unknown_command_is_refused(self):
        self.assertEqual(cli.main(["nope"]), 2)

    def test_no_command_shows_help(self):
        self.assertEqual(cli.main([]), 0)


if __name__ == "__main__":
    unittest.main()
