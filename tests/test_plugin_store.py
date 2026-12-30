"""The shelf of add-ons on this machine: what is there, and what installing costs."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import plugin_store as store


def plugin(**kwargs):
    base = {"id": "notes", "name": "دفتر ملاحظات", "version": "1.0",
            "source": "https://example.invalid/notes", "permissions": [],
            "state": "available"}
    base.update(kwargs)
    return base


def built(*entries):
    return store.shelf(list(entries))


class ShelfTests(unittest.TestCase):
    def test_a_good_entry_stays(self):
        self.assertEqual(len(store.shelf([plugin()])["entries"]), 1)

    def test_a_bad_entry_is_refused_by_name(self):
        answer = store.shelf([plugin(id="bad id")])
        self.assertEqual(answer["refused"][0]["id"], "bad id")

    def test_one_bad_entry_does_not_poison_the_shelf(self):
        answer = store.shelf([plugin(id="bad id"), plugin(id="notes")])
        self.assertEqual([entry["id"] for entry in answer["entries"]], ["notes"])

    def test_a_duplicate_id_is_refused(self):
        answer = store.shelf([plugin(), plugin()])
        self.assertEqual(len(answer["entries"]), 1)
        self.assertEqual(len(answer["refused"]), 1)

    def test_the_shelf_line_counts_the_entries(self):
        self.assertIn("1", store.shelf([plugin()])["line"])

    def test_the_shelf_line_mentions_a_refusal(self):
        self.assertIn("مرفوضة", store.shelf([plugin(id="x y")])["line"])

    def test_an_empty_shelf_says_so(self):
        self.assertEqual(store.shelf([])["line"], "الرف فاضي.")

    def test_a_shelf_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            store.shelf("notes")

    def test_a_permission_off_the_list_is_refused(self):
        self.assertEqual(len(store.shelf([plugin(permissions=["files.delete"])])["refused"]), 1)


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.items = built(
            plugin(id="notes", name="دفتر ملاحظات", permissions=["files.read"]),
            plugin(id="chat", name="محادثة", permissions=["network"]),
            plugin(id="shots", name="صور", permissions=["files.read", "camera"]),
        )

    def test_everything_comes_back_with_no_filter(self):
        self.assertEqual(store.search(self.items)["count"], 3)

    def test_a_permission_filter_narrows_it(self):
        self.assertEqual(store.search(self.items, permission="files.read")["count"], 2)

    def test_a_query_matches_the_name(self):
        self.assertEqual(store.search(self.items, query="محادثة")["count"], 1)

    def test_a_query_matches_the_id(self):
        self.assertEqual(store.search(self.items, query="chat")["count"], 1)

    def test_a_query_is_case_insensitive(self):
        self.assertEqual(store.search(self.items, query="CHAT")["count"], 1)

    def test_an_empty_query_filters_nothing(self):
        self.assertEqual(store.search(self.items, query="  ")["count"], 3)

    def test_the_results_are_sorted_by_name(self):
        names = [entry["name"] for entry in store.search(self.items)["entries"]]
        self.assertEqual(names, sorted(names))

    def test_a_permission_nobody_named_is_refused(self):
        with self.assertRaises(ValueError):
            store.search(self.items, permission="files.delete")

    def test_a_query_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            store.search(self.items, query=5)

    def test_a_shelf_that_was_not_built_is_refused(self):
        with self.assertRaises(ValueError):
            store.search([plugin()])

    def test_the_line_for_nothing_found(self):
        self.assertEqual(store.search(self.items, query="xyz")["line"], "مفيش إضافة مطابقة.")

    def test_the_line_names_the_permission(self):
        self.assertIn("network", store.search(self.items, permission="network")["line"])


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.items = built(plugin(id="notes", permissions=["files.read"]),
                           plugin(id="plain", name="بسيطة"),
                           plugin(id="done", state="installed"))

    def test_an_entry_with_its_permission_may_be_installed(self):
        self.assertTrue(store.install(self.items, "notes", ["files.read"])["ok"])

    def test_an_entry_with_no_permissions_may_be_installed(self):
        self.assertTrue(store.install(self.items, "plain")["ok"])

    def test_a_missing_permission_stops_it(self):
        self.assertFalse(store.install(self.items, "notes")["ok"])

    def test_the_missing_permission_is_named(self):
        self.assertEqual(store.install(self.items, "notes")["missing"], ["files.read"])

    def test_the_reason_names_the_missing_permission(self):
        self.assertIn("files.read", store.install(self.items, "notes")["reason"])

    def test_an_unknown_id_is_refused(self):
        self.assertFalse(store.install(self.items, "nope")["ok"])

    def test_an_unknown_id_says_so(self):
        self.assertEqual(store.install(self.items, "nope")["reason"], store.NOT_FOUND)

    def test_an_installed_entry_says_it_is_installed(self):
        self.assertEqual(store.install(self.items, "done")["reason"], store.INSTALLED)

    def test_an_empty_id_is_refused(self):
        with self.assertRaises(ValueError):
            store.install(self.items, "  ")

    def test_a_grant_off_the_list_grants_nothing(self):
        self.assertFalse(store.install(self.items, "notes", ["files.delete"])["ok"])

    def test_a_ready_install_carries_the_permissions(self):
        self.assertEqual(store.install(self.items, "notes", ["files.read"])["permissions"],
                         ["files.read"])


class SourceTests(unittest.TestCase):
    def test_the_module_downloads_nothing(self):
        source = (LIB / "plugin_store.py").read_text(encoding="utf-8")
        for name in ("urllib", "requests", "socket", "subprocess", "open("):
            self.assertNotIn(name, source)

    def test_the_module_uses_the_runner_contract(self):
        source = (LIB / "plugin_store.py").read_text(encoding="utf-8")
        self.assertIn("plugin_runner", source)


if __name__ == "__main__":
    unittest.main()
