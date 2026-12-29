"""The dock keeps the owner's order, shows what runs, and never guesses."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import dock_pins


class PinTests(unittest.TestCase):
    def test_pinning_adds_at_the_end(self):
        self.assertEqual(dock_pins.pin([], "files"), ["files"])

    def test_pinning_twice_changes_nothing(self):
        self.assertEqual(dock_pins.pin(["files"], "files"), ["files"])

    def test_a_place_can_be_named(self):
        self.assertEqual(dock_pins.pin(["files", "studio"], "hub", 0), ["hub", "files", "studio"])

    def test_a_place_past_the_end_goes_to_the_end(self):
        self.assertEqual(dock_pins.pin(["files"], "hub", 99), ["files", "hub"])

    def test_a_negative_place_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.pin(["files"], "hub", -1)

    def test_an_empty_id_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.pin([], "  ")

    def test_the_dock_has_a_limit(self):
        full = [str(i) for i in range(dock_pins.PIN_LIMIT)]
        with self.assertRaises(ValueError):
            dock_pins.pin(full, "one-more")

    def test_unpinning_something_absent_is_not_an_error(self):
        self.assertEqual(dock_pins.unpin(["files"], "hub"), ["files"])

    def test_unpinning_keeps_the_rest_in_order(self):
        self.assertEqual(dock_pins.unpin(["a", "b", "c"], "b"), ["a", "c"])

    def test_is_pinned_reads_the_list(self):
        self.assertTrue(dock_pins.is_pinned(["files"], "files"))
        self.assertFalse(dock_pins.is_pinned(["files"], "hub"))


class OrderTests(unittest.TestCase):
    def test_moving_to_the_front(self):
        self.assertEqual(dock_pins.move(["a", "b", "c"], "c", 0), ["c", "a", "b"])

    def test_moving_to_the_end(self):
        self.assertEqual(dock_pins.move(["a", "b", "c"], "a", 2), ["b", "c", "a"])

    def test_moving_something_absent_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.move(["a"], "z", 0)

    def test_a_place_outside_the_dock_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.move(["a", "b"], "a", 5)


class IndicatorTests(unittest.TestCase):
    def test_a_pinned_running_app_shows_both(self):
        rows = dock_pins.indicators(["files"], ["files"])
        self.assertEqual(rows, [{"app": "files", "pinned": True, "running": True}])

    def test_a_pinned_app_that_is_closed_is_not_running(self):
        rows = dock_pins.indicators(["files"], [])
        self.assertFalse(rows[0]["running"])

    def test_a_running_app_that_is_not_pinned_still_shows(self):
        rows = dock_pins.indicators(["files"], ["files", "hub"])
        self.assertEqual([row["app"] for row in rows], ["files", "hub"])
        self.assertFalse(rows[1]["pinned"])

    def test_order_follows_the_pins(self):
        rows = dock_pins.indicators(["b", "a"], [])
        self.assertEqual([row["app"] for row in rows], ["b", "a"])


class RecordTests(unittest.TestCase):
    def test_a_record_round_trips(self):
        data = dock_pins.to_dict(["files", "hub"])
        self.assertEqual(dock_pins.from_dict(data), ["files", "hub"])

    def test_a_record_carries_its_format(self):
        self.assertEqual(dock_pins.to_dict([])["format"], dock_pins.FORMAT)

    def test_an_unknown_format_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.from_dict({"format": 99, "pins": []})

    def test_something_that_is_not_a_record_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.from_dict(["files"])

    def test_a_record_without_a_format_is_refused(self):
        with self.assertRaises(ValueError):
            dock_pins.from_dict({"pins": []})


if __name__ == "__main__":
    unittest.main()
