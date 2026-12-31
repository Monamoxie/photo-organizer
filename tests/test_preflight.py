import io
import unittest
from contextlib import redirect_stderr
from unittest import mock

from photo_organizer import __main__ as cli
from photo_organizer import preflight
from photo_organizer.preflight import Requirement


def need(name, ok, fix="do this"):
    return Requirement(name, lambda: ok, fix)


class ChecklistTests(unittest.TestCase):
    def test_only_unmet_requirements_are_failures(self):
        needs = [need("a", True), need("b", False), need("c", True)]
        self.assertEqual([n.name for n in preflight.failures(needs)], ["b"])

    def test_the_checklist_shows_the_fix_under_a_missing_item(self):
        text, good = preflight.checklist([need("a", True), need("b", False, "install b")])
        self.assertFalse(good)
        self.assertIn("[ok]      a", text)
        self.assertIn("[missing] b", text)
        self.assertIn("install b", text)

    def test_all_met_is_good(self):
        self.assertTrue(preflight.checklist([need("a", True)])[1])


class RequirementsTests(unittest.TestCase):
    def test_only_review_needs_sips(self):
        names = lambda command: [n.name for n in preflight.requirements(command)]
        self.assertTrue(any("sips" in n for n in names("review")))
        self.assertFalse(any("sips" in n for n in names("export")))

    def test_every_photos_command_needs_osxphotos_and_a_mac(self):
        for command in preflight.NEEDS_PHOTOS:
            names = [n.name for n in preflight.requirements(command)]
            self.assertIn("osxphotos", names)
            self.assertIn("A Mac (macOS)", names)


class ProblemsTests(unittest.TestCase):
    def test_nothing_to_say_when_all_is_met(self):
        with mock.patch.object(preflight, "requirements", return_value=[need("a", True)]):
            self.assertIsNone(preflight.problems("review"))

    def test_the_same_fix_is_shown_once(self):
        needs = [need("one", False, "same fix"), need("two", False, "same fix")]
        with mock.patch.object(preflight, "requirements", return_value=needs):
            message = preflight.problems("review")
        self.assertEqual(message.count("same fix"), 1)
        self.assertIn("one, two", message)


class SetupTests(unittest.TestCase):
    def test_steps_are_only_what_is_missing(self):
        self.assertEqual(preflight.setup_steps(False, False), ["uv", "osxphotos"])
        self.assertEqual(preflight.setup_steps(True, False), ["osxphotos"])
        self.assertEqual(preflight.setup_steps(True, True), [])


class HandOverTests(unittest.TestCase):
    def test_no_hand_over_once_already_handed_over(self):
        self.assertIsNone(preflight.other_python())  # tests set PHOTO_ORGANIZER_REEXEC


class CommandGateTests(unittest.TestCase):
    def test_a_photos_command_refuses_to_start_when_something_is_missing(self):
        with mock.patch.object(preflight, "problems", return_value="missing stuff"):
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(cli.main(["organise"]), 1)
        self.assertIn("missing stuff", err.getvalue())

    def test_help_for_a_command_works_without_the_requirements(self):
        with mock.patch.object(preflight, "problems", return_value="missing stuff"):
            with self.assertRaises(SystemExit) as done:
                cli.main(["organise", "--help"])
        self.assertEqual(done.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
