"""Five widgets, one of each, in the owner's order and at the size he picked."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from widget_board import (DEFAULT_SIZE, OK, REFUSED, SIZES, WIDGETS, active, add, clean,
                          describe, move, remove, resize, size_of, waiting)


class CleanTests(unittest.TestCase):
    def test_an_empty_desktop_stays_empty(self):
        self.assertEqual(clean([]), [])

    def test_the_order_given_is_the_order_kept(self):
        board = [{"widget": "notes"}, {"widget": "clock"}]
        self.assertEqual(active(board), ["notes", "clock"])

    def test_an_unknown_widget_is_dropped(self):
        self.assertEqual(active([{"widget": "radio"}]), [])

    def test_the_same_widget_twice_is_kept_once(self):
        board = [{"widget": "clock"}, {"widget": "clock"}]
        self.assertEqual(active(board), ["clock"])

    def test_a_widget_without_a_size_gets_the_default(self):
        self.assertEqual(size_of([{"widget": "clock"}], "clock"), DEFAULT_SIZE)

    def test_a_size_that_is_not_one_of_the_three_falls_back(self):
        self.assertEqual(size_of([{"widget": "clock", "size": "huge"}], "clock"), DEFAULT_SIZE)

    def test_a_desktop_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            clean({"widget": "clock"})

    def test_each_entry_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            clean(["clock"])

    def test_the_five_widgets_are_the_ones_asked_for(self):
        self.assertEqual(set(WIDGETS), {"clock", "weather", "calendar", "tasks", "notes"})

    def test_a_widget_that_is_not_on_has_no_size(self):
        self.assertIsNone(size_of([], "clock"))


class AddTests(unittest.TestCase):
    def test_a_widget_can_be_turned_on(self):
        result = add([], "clock")
        self.assertEqual(result["state"], OK)
        self.assertEqual(active(result["board"]), ["clock"])

    def test_a_new_widget_goes_last_by_default(self):
        result = add([{"widget": "clock"}], "notes")
        self.assertEqual(active(result["board"]), ["clock", "notes"])

    def test_a_widget_can_be_placed_first(self):
        result = add([{"widget": "clock"}], "notes", position=0)
        self.assertEqual(active(result["board"]), ["notes", "clock"])

    def test_a_place_past_the_end_appends(self):
        result = add([{"widget": "clock"}], "notes", position=9)
        self.assertEqual(active(result["board"]), ["clock", "notes"])

    def test_a_widget_that_is_already_on_is_refused(self):
        result = add([{"widget": "clock"}], "clock")
        self.assertEqual(result["state"], REFUSED)
        self.assertEqual(active(result["board"]), ["clock"])

    def test_a_refused_add_says_the_widget_is_already_there(self):
        self.assertIn("already", add([{"widget": "clock"}], "clock")["reason"])

    def test_a_widget_can_be_added_at_a_size(self):
        result = add([], "weather", size="large")
        self.assertEqual(size_of(result["board"], "weather"), "large")

    def test_a_size_that_is_not_one_of_the_three_is_refused(self):
        with self.assertRaises(ValueError):
            add([], "clock", size="huge")

    def test_an_unknown_widget_cannot_be_added(self):
        with self.assertRaises(ValueError):
            add([], "radio")

    def test_the_original_board_is_not_edited(self):
        board = [{"widget": "clock"}]
        add(board, "notes")
        self.assertEqual(len(board), 1)


class RemoveTests(unittest.TestCase):
    def test_a_widget_can_be_turned_off(self):
        result = remove([{"widget": "clock"}, {"widget": "notes"}], "clock")
        self.assertEqual(active(result["board"]), ["notes"])

    def test_a_widget_that_is_not_on_cannot_be_turned_off(self):
        result = remove([{"widget": "clock"}], "notes")
        self.assertEqual(result["state"], REFUSED)

    def test_turning_everything_off_leaves_an_empty_desktop(self):
        result = remove([{"widget": "clock"}], "clock")
        self.assertEqual(result["board"], [])

    def test_an_unknown_widget_cannot_be_removed(self):
        with self.assertRaises(ValueError):
            remove([], "radio")


class ResizeTests(unittest.TestCase):
    def test_a_widget_can_change_size(self):
        result = resize([{"widget": "clock"}], "clock", "small")
        self.assertEqual(size_of(result["board"], "clock"), "small")

    def test_the_same_size_changes_nothing(self):
        result = resize([{"widget": "clock", "size": "large"}], "clock", "large")
        self.assertEqual(result["state"], REFUSED)

    def test_a_widget_that_is_not_on_cannot_be_resized(self):
        result = resize([], "clock", "large")
        self.assertEqual(result["state"], REFUSED)

    def test_every_size_the_owner_asked_for_is_accepted(self):
        for size in SIZES:
            other = "large" if size != "large" else "small"
            board = [{"widget": "notes", "size": other}]
            self.assertEqual(resize(board, "notes", size)["state"], OK)


class MoveTests(unittest.TestCase):
    def test_a_widget_can_move_to_another_place(self):
        board = [{"widget": "clock"}, {"widget": "notes"}]
        result = move(board, "notes", 0)
        self.assertEqual(active(result["board"]), ["notes", "clock"])

    def test_a_place_past_the_end_is_refused(self):
        result = move([{"widget": "clock"}], "clock", 5)
        self.assertEqual(result["state"], REFUSED)

    def test_a_negative_place_is_refused(self):
        result = move([{"widget": "clock"}, {"widget": "notes"}], "clock", -1)
        self.assertEqual(result["state"], REFUSED)

    def test_moving_to_its_own_place_changes_nothing(self):
        board = [{"widget": "clock"}, {"widget": "notes"}]
        result = move(board, "notes", 1)
        self.assertEqual(result["state"], REFUSED)

    def test_a_place_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            move([{"widget": "clock"}], "clock", "first")

    def test_a_widget_that_is_not_on_cannot_move(self):
        result = move([{"widget": "clock"}], "notes", 0)
        self.assertEqual(result["state"], REFUSED)


class WaitingTests(unittest.TestCase):
    def test_the_clock_needs_nothing(self):
        self.assertEqual(waiting([{"widget": "clock"}]), [])

    def test_the_weather_needs_a_place(self):
        self.assertEqual(waiting([{"widget": "weather"}]),
                         [{"widget": "weather", "needs": "place"}])

    def test_the_calendar_and_the_tasks_need_an_account(self):
        needs = [item["widget"] for item in waiting([{"widget": "calendar"}, {"widget": "tasks"}])]
        self.assertEqual(needs, ["calendar", "tasks"])

    def test_a_widget_that_is_off_asks_for_nothing(self):
        self.assertEqual(waiting([]), [])


class DescribeTests(unittest.TestCase):
    def test_a_change_is_reported(self):
        self.assertTrue(describe(add([], "clock")).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        self.assertTrue(describe(add([{"widget": "clock"}], "clock")).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
