"""The panel counts only what would really leave, and keeps the rest at home."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import privacy_panel as panel


class ItemTests(unittest.TestCase):
    def test_a_piece_carries_its_kind_size_and_service(self):
        one = panel.item("question", 100, "search")
        self.assertEqual((one["kind"], one["bytes"], one["service"]), ("question", 100, "search"))

    def test_a_kind_nobody_knows_is_refused(self):
        with self.assertRaises(ValueError):
            panel.item("telepathy", 10, "local")

    def test_a_service_nobody_knows_is_refused(self):
        with self.assertRaises(ValueError):
            panel.item("question", 10, "somewhere")

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            panel.item("question", -1, "local")

    def test_a_size_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            panel.item("question", "big", "local")

    def test_a_list_of_pieces_is_checked(self):
        kept = panel.clean([{"kind": "question", "bytes": 10, "service": "local"}])
        self.assertEqual(len(kept), 1)

    def test_something_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            panel.clean({"kind": "question"})

    def test_a_piece_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            panel.clean(["question"])


class EnabledTests(unittest.TestCase):
    def test_the_local_answer_is_always_allowed(self):
        self.assertIn(panel.LOCAL, panel.enabled_services(None))

    def test_nothing_else_is_allowed_by_default(self):
        self.assertEqual(panel.enabled_services(None), (panel.LOCAL,))

    def test_a_service_can_be_allowed(self):
        self.assertIn("search", panel.enabled_services(["search"]))

    def test_the_same_service_twice_is_kept_once(self):
        self.assertEqual(panel.enabled_services(["search", "search"]).count("search"), 1)

    def test_a_service_nobody_knows_is_refused(self):
        with self.assertRaises(ValueError):
            panel.enabled_services(["telepathy"])

    def test_the_allowed_services_must_be_a_list(self):
        with self.assertRaises(ValueError):
            panel.enabled_services("search")


class OutboundTests(unittest.TestCase):
    def test_nothing_leaves_when_nothing_is_allowed(self):
        items = [panel.item("question", 100, "search")]
        self.assertEqual(panel.outbound(items, None), [])

    def test_an_allowed_service_carries_its_piece(self):
        items = [panel.item("question", 100, "search")]
        self.assertEqual(len(panel.outbound(items, ["search"])), 1)

    def test_the_local_piece_never_leaves(self):
        items = [panel.item("question", 100, "local")]
        self.assertEqual(panel.outbound(items, ["search"]), [])

    def test_what_stays_is_what_did_not_leave(self):
        items = [panel.item("question", 100, "search"), panel.item("question", 50, "local")]
        self.assertEqual(len(panel.staying(items, None)), 2)

    def test_an_allowed_piece_does_not_stay(self):
        items = [panel.item("question", 100, "search")]
        self.assertEqual(panel.staying(items, ["search"]), [])


class HumanTests(unittest.TestCase):
    def test_a_few_bytes_are_bytes(self):
        self.assertEqual(panel.human(900), "900 B")

    def test_a_thousand_bytes_are_kilobytes(self):
        self.assertEqual(panel.human(2048), "2.0 KB")

    def test_a_million_bytes_are_megabytes(self):
        self.assertEqual(panel.human(3 * 1024 * 1024), "3.0 MB")

    def test_a_gigabyte_is_gigabytes(self):
        self.assertEqual(panel.human(2 * 1024 ** 3), "2.0 GB")


class PanelTests(unittest.TestCase):
    def test_the_total_counts_only_what_leaves(self):
        items = [panel.item("question", 1000, "search"), panel.item("file", 5000, "local")]
        self.assertEqual(panel.panel(items, None)["outbound_bytes"], 0)

    def test_an_allowed_service_adds_to_the_total(self):
        items = [panel.item("question", 1000, "search"), panel.item("file", 5000, "local")]
        self.assertEqual(panel.panel(items, ["search"])["outbound_bytes"], 1000)

    def test_the_panel_says_the_total_in_words(self):
        items = [panel.item("file", 2 * 1024 * 1024, "cloud-model")]
        self.assertEqual(panel.panel(items, ["cloud-model"])["outbound"], "2.0 MB")

    def test_the_panel_splits_the_total_by_service(self):
        items = [panel.item("question", 1024, "search"), panel.item("file", 2048, "cloud-model")]
        split = panel.panel(items, ["search", "cloud-model"])["by_service"]
        self.assertEqual(split["search"], "1.0 KB")
        self.assertEqual(split["cloud-model"], "2.0 KB")

    def test_the_panel_counts_what_stays(self):
        items = [panel.item("file", 5000, "local")]
        self.assertEqual(panel.panel(items, None)["staying_count"], 1)

    def test_the_panel_says_how_many_pieces_there_are(self):
        items = [panel.item("question", 1, "local"), panel.item("question", 1, "local")]
        self.assertIn("2", panel.panel(items, None)["reason"])

    def test_a_panel_with_nothing_leaving_says_nothing_leaves(self):
        items = [panel.item("question", 1, "local")]
        self.assertTrue(panel.panel(items, None)["outbound"].startswith("0"))


class AllowTests(unittest.TestCase):
    def test_the_local_answer_is_always_allowed(self):
        self.assertTrue(panel.allow("local", False)["allowed"])

    def test_a_service_that_is_not_allowed_says_so(self):
        self.assertEqual(panel.allow("search", False)["state"], panel.REFUSED)

    def test_a_service_that_is_allowed_says_so(self):
        self.assertTrue(panel.allow("search", True)["allowed"])

    def test_a_service_nobody_knows_is_refused(self):
        with self.assertRaises(ValueError):
            panel.allow("telepathy", True)

    def test_an_answer_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            panel.allow("search", "yes")


class DescribeTests(unittest.TestCase):
    def test_a_panel_is_described(self):
        items = [panel.item("question", 1, "local")]
        self.assertIn("leave", panel.describe(panel.panel(items, None)))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            panel.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
