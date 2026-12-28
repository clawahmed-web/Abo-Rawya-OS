"""Layers on one page: added, moved, resized, ordered, and found under a click."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import design_studio as studio


def layer(name="Title", kind="text", x=0, y=0, width=400, height=200):
    return {"name": name, "kind": kind, "x": x, "y": y, "width": width, "height": height}


class CleanTests(unittest.TestCase):
    def test_an_empty_page_stays_empty(self):
        self.assertEqual(studio.clean([]), [])

    def test_the_order_given_is_the_drawing_order(self):
        page = [layer("Back"), layer("Front")]
        self.assertEqual(studio.names(page), ["Back", "Front"])

    def test_a_layer_that_falls_off_the_page_is_refused(self):
        with self.assertRaises(ValueError):
            studio.clean([layer(x=1900, width=400)])

    def test_a_layer_without_a_size_is_refused(self):
        with self.assertRaises(ValueError):
            studio.clean([layer(width=0)])

    def test_a_layer_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            studio.clean([layer(name="  ")])

    def test_a_layer_of_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            studio.clean([layer(kind="video")])

    def test_the_same_name_twice_is_kept_once(self):
        self.assertEqual(studio.names([layer("A"), layer("A", x=10)]), ["A"])

    def test_a_page_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            studio.clean(layer())

    def test_a_place_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            studio.clean([layer(x="left")])


class FindTests(unittest.TestCase):
    def test_a_layer_can_be_found_by_name(self):
        self.assertEqual(studio.find([layer("A")], "A")["name"], "A")

    def test_a_missing_layer_is_nothing(self):
        self.assertIsNone(studio.find([layer("A")], "B"))

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            studio.find([], " ")


class AddTests(unittest.TestCase):
    def test_a_layer_goes_to_the_front(self):
        result = studio.add([layer("A")], layer("B"))
        self.assertEqual(studio.names(result["layers"]), ["A", "B"])

    def test_a_layer_already_there_is_refused(self):
        result = studio.add([layer("A")], layer("A", x=10))
        self.assertEqual(result["state"], studio.REFUSED)

    def test_a_refused_add_keeps_the_page_as_it_was(self):
        result = studio.add([layer("A")], layer("A"))
        self.assertEqual(studio.names(result["layers"]), ["A"])

    def test_a_full_page_refuses_another_layer(self):
        page = [layer("L{}".format(index), x=index) for index in range(studio.MAX_LAYERS)]
        result = studio.add(page, layer("One more", x=500))
        self.assertEqual(result["state"], studio.REFUSED)

    def test_a_layer_that_falls_off_cannot_be_added(self):
        with self.assertRaises(ValueError):
            studio.add([], layer(x=2000))


class RemoveTests(unittest.TestCase):
    def test_a_layer_can_be_taken_off(self):
        result = studio.remove([layer("A"), layer("B")], "A")
        self.assertEqual(studio.names(result["layers"]), ["B"])

    def test_a_layer_that_is_not_there_cannot_be_removed(self):
        self.assertEqual(studio.remove([layer("A")], "B")["state"], studio.REFUSED)

    def test_taking_the_last_layer_leaves_an_empty_page(self):
        self.assertEqual(studio.remove([layer("A")], "A")["layers"], [])


class MoveTests(unittest.TestCase):
    def test_a_layer_can_move(self):
        result = studio.move([layer("A")], "A", 100, 100)
        self.assertEqual(studio.find(result["layers"], "A")["x"], 100)

    def test_a_move_off_the_page_is_refused(self):
        result = studio.move([layer("A")], "A", 1900, 0)
        self.assertEqual(result["state"], studio.REFUSED)

    def test_a_negative_place_is_refused(self):
        self.assertEqual(studio.move([layer("A")], "A", -5, 0)["state"], studio.REFUSED)

    def test_moving_where_it_already_is_changes_nothing(self):
        self.assertEqual(studio.move([layer("A")], "A", 0, 0)["state"], studio.REFUSED)

    def test_a_layer_that_is_not_there_cannot_move(self):
        self.assertEqual(studio.move([layer("A")], "B", 10, 10)["state"], studio.REFUSED)

    def test_a_place_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            studio.move([layer("A")], "A", "right", 0)


class ResizeTests(unittest.TestCase):
    def test_a_layer_can_be_resized(self):
        result = studio.resize([layer("A")], "A", 500, 300)
        self.assertEqual(studio.find(result["layers"], "A")["width"], 500)

    def test_a_size_of_nothing_is_refused(self):
        self.assertEqual(studio.resize([layer("A")], "A", 0, 10)["state"], studio.REFUSED)

    def test_a_size_that_leaves_the_page_is_refused(self):
        self.assertEqual(studio.resize([layer("A")], "A", 2000, 200)["state"], studio.REFUSED)

    def test_the_same_size_changes_nothing(self):
        self.assertEqual(studio.resize([layer("A")], "A", 400, 200)["state"], studio.REFUSED)

    def test_a_layer_that_is_not_there_cannot_be_resized(self):
        self.assertEqual(studio.resize([layer("A")], "B", 10, 10)["state"], studio.REFUSED)


class OrderTests(unittest.TestCase):
    def test_a_layer_can_come_to_the_front(self):
        page = [layer("A"), layer("B"), layer("C")]
        result = studio.to_front(page, "A")
        self.assertEqual(studio.names(result["layers"]), ["B", "C", "A"])

    def test_a_layer_can_go_to_the_back(self):
        page = [layer("A"), layer("B"), layer("C")]
        result = studio.to_back(page, "C")
        self.assertEqual(studio.names(result["layers"]), ["C", "A", "B"])

    def test_a_layer_already_in_front_changes_nothing(self):
        self.assertEqual(studio.to_front([layer("A"), layer("B")], "B")["state"], studio.REFUSED)

    def test_a_layer_already_at_the_back_changes_nothing(self):
        self.assertEqual(studio.to_back([layer("A"), layer("B")], "A")["state"], studio.REFUSED)

    def test_a_layer_that_is_not_there_cannot_be_ordered(self):
        self.assertEqual(studio.to_front([layer("A")], "B")["state"], studio.REFUSED)


class ClickTests(unittest.TestCase):
    def test_a_click_lands_on_the_layer_under_it(self):
        page = [layer("A", x=0, y=0, width=400, height=200)]
        self.assertEqual(studio.under(page, 10, 10)["name"], "A")

    def test_the_frontmost_layer_wins(self):
        page = [layer("Back", x=0, y=0, width=400, height=200),
                layer("Front", x=0, y=0, width=400, height=200)]
        self.assertEqual(studio.under(page, 10, 10)["name"], "Front")

    def test_a_click_on_nothing_returns_nothing(self):
        page = [layer("A", x=0, y=0, width=400, height=200)]
        self.assertIsNone(studio.under(page, 900, 900))

    def test_the_right_edge_is_outside_the_layer(self):
        page = [layer("A", x=0, y=0, width=400, height=200)]
        self.assertIsNone(studio.under(page, 400, 10))

    def test_a_click_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            studio.under([], "left", 0)


class DescribeTests(unittest.TestCase):
    def test_a_change_is_reported(self):
        self.assertTrue(studio.describe(studio.add([], layer("A"))).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        self.assertTrue(studio.describe(studio.add([layer("A")], layer("A"))).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            studio.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
