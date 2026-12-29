"""Restoring from the newest verified checkpoint, and saying why not the others."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import checkpoint_pick

HASH = "a" * 64
NOW = "2026-12-29T12:00:00Z"


def cp(name="one", created="2026-12-29T04:00:00Z", verified=True, manifest=HASH, size=10):
    return {"name": name, "created": created, "manifest": manifest, "bytes": size, "verified": verified}


class ChooseTests(unittest.TestCase):
    def test_the_newest_verified_checkpoint_wins(self):
        rows = [cp("old", "2026-12-28T04:00:00Z"), cp("new", "2026-12-29T04:00:00Z")]
        self.assertEqual(checkpoint_pick.choose(rows, NOW)["chosen"], "new")

    def test_an_unverified_checkpoint_is_never_chosen(self):
        rows = [cp("good", "2026-12-28T04:00:00Z"), cp("unchecked", "2026-12-29T04:00:00Z", verified=False)]
        self.assertEqual(checkpoint_pick.choose(rows, NOW)["chosen"], "good")

    def test_an_unverified_checkpoint_says_why(self):
        rows = [cp("unchecked", verified=False)]
        report = checkpoint_pick.choose(rows, NOW)
        self.assertIn("verified", report["rejected"][0]["why"])

    def test_a_checkpoint_dated_after_now_is_refused(self):
        rows = [cp("future", "2027-01-01T00:00:00Z")]
        self.assertIsNone(checkpoint_pick.choose(rows, NOW)["chosen"])

    def test_a_future_checkpoint_says_why(self):
        rows = [cp("future", "2027-01-01T00:00:00Z")]
        report = checkpoint_pick.choose(rows, NOW)
        self.assertIn("after now", report["rejected"][0]["why"])

    def test_an_empty_list_chooses_nothing_and_says_so(self):
        report = checkpoint_pick.choose([], NOW)
        self.assertIsNone(report["chosen"])
        self.assertEqual(report["reason"], checkpoint_pick.NO_CANDIDATE)

    def test_the_chosen_checkpoint_carries_its_manifest(self):
        report = checkpoint_pick.choose([cp()], NOW)
        self.assertEqual(report["manifest"], HASH)

    def test_an_older_verified_checkpoint_says_why_it_was_left(self):
        rows = [cp("old", "2026-12-28T04:00:00Z"), cp("new", "2026-12-29T04:00:00Z")]
        report = checkpoint_pick.choose(rows, NOW)
        self.assertEqual(report["rejected"][0]["name"], "old")

    def test_a_duplicate_name_is_refused(self):
        rows = [cp("one"), cp("one", "2026-12-29T05:00:00Z")]
        report = checkpoint_pick.choose(rows, NOW)
        self.assertIn("already listed", report["rejected"][0]["why"])

    def test_the_report_counts_what_it_looked_at(self):
        rows = [cp("a"), cp("b", verified=False)]
        report = checkpoint_pick.choose(rows, NOW)
        self.assertEqual(report["checked"], 2)

    def test_offsets_are_compared_as_instants(self):
        rows = [cp("plus2", "2026-12-29T10:00:00+02:00"), cp("utc", "2026-12-29T09:00:00Z")]
        self.assertEqual(checkpoint_pick.choose(rows, NOW)["chosen"], "plus2")

    def test_a_later_utc_stamp_wins_over_an_earlier_offset_stamp(self):
        rows = [cp("plus2", "2026-12-29T08:00:00+02:00"), cp("utc", "2026-12-29T09:00:00Z")]
        self.assertEqual(checkpoint_pick.choose(rows, NOW)["chosen"], "utc")


class RecordTests(unittest.TestCase):
    def test_a_checkpoint_without_a_name_is_rejected(self):
        report = checkpoint_pick.choose([{"name": "  ", "created": "2026-12-29T04:00:00Z", "manifest": HASH}], NOW)
        self.assertIsNone(report["chosen"])
        self.assertIn("name", report["rejected"][0]["why"])

    def test_a_checkpoint_without_a_timestamp_is_rejected(self):
        report = checkpoint_pick.choose([{"name": "one", "created": "yesterday", "manifest": HASH}], NOW)
        self.assertIsNone(report["chosen"])
        self.assertIn("timestamp", report["rejected"][0]["why"])

    def test_a_checkpoint_without_a_manifest_is_rejected(self):
        report = checkpoint_pick.choose([{"name": "one", "created": "2026-12-29T04:00:00Z"}], NOW)
        self.assertIsNone(report["chosen"])
        self.assertIn("manifest", report["rejected"][0]["why"])

    def test_a_short_manifest_is_rejected(self):
        report = checkpoint_pick.choose([cp(manifest="abc")], NOW)
        self.assertIsNone(report["chosen"])
        self.assertIn("manifest", report["rejected"][0]["why"])

    def test_a_negative_size_is_rejected(self):
        report = checkpoint_pick.choose([cp(size=-1)], NOW)
        self.assertIsNone(report["chosen"])
        self.assertIn("size", report["rejected"][0]["why"])

    def test_a_broken_record_is_reported_not_fatal(self):
        rows = [{"name": "broken", "created": "nope"}, cp("good")]
        report = checkpoint_pick.choose(rows, NOW)
        self.assertEqual(report["chosen"], "good")
        self.assertEqual(report["rejected"][0]["name"], "broken")

    def test_checkpoints_must_be_a_list(self):
        with self.assertRaises(ValueError):
            checkpoint_pick.choose({"name": "one"}, NOW)

    def test_now_must_be_a_timestamp(self):
        with self.assertRaises(ValueError):
            checkpoint_pick.choose([cp()], "noon")

    def test_verified_must_be_true_not_truthy(self):
        rows = [dict(cp("stringy"), verified="yes")]
        self.assertIsNone(checkpoint_pick.choose(rows, NOW)["chosen"])

    def test_the_input_is_not_changed(self):
        rows = [cp()]
        before = dict(rows[0])
        checkpoint_pick.choose(rows, NOW)
        self.assertEqual(rows[0], before)


if __name__ == "__main__":
    unittest.main()
