"""The run ledger must be bounded, honest, and able to forget one application."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from run_ledger import (ALLOW, MAX_ENTRIES, MAX_PER_APP, REFUSE, add_entry, app_history,
                        describe, revoke_plan)

DIGEST = "c" * 64


def entry(**changes):
    base = {"run_id": "run-1", "app": "Genshin", "path": "/home/owner/Genshin.exe",
            "sha256": DIGEST, "route": "wine", "outcome": "finished",
            "started_at": "2026-12-28T09:00:00"}
    base.update(changes)
    return base


class AddTests(unittest.TestCase):
    def test_a_valid_run_is_recorded(self):
        ledger = add_entry([], entry())
        self.assertEqual(len(ledger), 1)
        self.assertEqual(ledger[0]["sha256"], DIGEST)

    def test_a_duplicate_run_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry([entry()], entry())

    def test_an_unknown_route_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry([], entry(route="teleport"))

    def test_an_unknown_outcome_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry([], entry(outcome="maybe"))

    def test_a_short_digest_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry([], entry(sha256="abc"))

    def test_a_non_hex_digest_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry([], entry(sha256="z" * 64))

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry([], entry(app="   "))

    def test_the_ledger_is_capped_per_application(self):
        ledger = []
        for index in range(MAX_PER_APP + 5):
            ledger = add_entry(ledger, entry(run_id="run-{}".format(index)))
        self.assertEqual(len(ledger), MAX_PER_APP)
        self.assertEqual(ledger[-1]["run_id"], "run-{}".format(MAX_PER_APP + 4))

    def test_the_ledger_is_capped_in_total(self):
        ledger = []
        for index in range(MAX_ENTRIES + 10):
            ledger = add_entry(ledger, entry(run_id="run-{}".format(index),
                                             app="app-{}".format(index)))
        self.assertEqual(len(ledger), MAX_ENTRIES)

    def test_a_non_list_ledger_is_refused(self):
        with self.assertRaises(ValueError):
            add_entry({}, entry())


class HistoryTests(unittest.TestCase):
    def test_history_is_newest_first_and_filtered(self):
        ledger = add_entry(add_entry(add_entry([], entry()),
                                     entry(run_id="run-2")),
                           entry(run_id="run-3", app="Other"))
        history = app_history(ledger, "Genshin")
        self.assertEqual([item["run_id"] for item in history], ["run-2", "run-1"])

    def test_unknown_application_has_no_history(self):
        self.assertEqual(app_history([], "Nothing"), [])


class RevokeTests(unittest.TestCase):
    def build(self):
        return add_entry(add_entry([], entry()), entry(run_id="run-2"))

    def test_revoking_forgets_the_runs(self):
        result = revoke_plan(self.build(), "Genshin")
        self.assertEqual(result["state"], ALLOW)
        self.assertEqual(result["runs"], 2)
        self.assertTrue(any("recorded run" in step for step in result["steps"]))

    def test_revoking_an_unknown_application_is_refused(self):
        result = revoke_plan(self.build(), "Nothing")
        self.assertEqual(result["state"], REFUSE)

    def test_a_running_application_blocks_revoking(self):
        result = revoke_plan(self.build(), "Genshin", app_running=True)
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("still running", result["reasons"][0])

    def test_deleting_data_without_a_folder_is_refused(self):
        result = revoke_plan(self.build(), "Genshin", delete_data=True)
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("data folder", result["reasons"][0])

    def test_deleting_data_names_the_folder_and_its_limit(self):
        result = revoke_plan(self.build(), "Genshin",
                             prefix="/home/owner/.local/share/abo-rawya/wine/genshin-1",
                             delete_data=True)
        self.assertEqual(result["state"], ALLOW)
        text = " ".join(result["steps"])
        self.assertIn("delete the data folder", text)
        self.assertIn("not touched", text)

    def test_without_deleting_data_the_folder_is_not_mentioned(self):
        result = revoke_plan(self.build(), "Genshin",
                             prefix="/home/owner/.local/share/abo-rawya/wine/genshin-1")
        self.assertFalse(any("delete the data folder" in step for step in result["steps"]))


class DescribeTests(unittest.TestCase):
    def test_allowed_sentence(self):
        result = revoke_plan(add_entry([], entry()), "Genshin")
        self.assertTrue(describe(result).startswith("Allowed"))

    def test_refused_sentence(self):
        result = revoke_plan([], "Genshin")
        self.assertTrue(describe(result).startswith("Refused"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "sure"})


if __name__ == "__main__":
    unittest.main()
