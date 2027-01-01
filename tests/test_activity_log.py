"""The activity log shows the real trail, newest first, and says whether it holds.

Three things these tests protect: the page never invents an entry, it shows the
newest entries rather than the oldest, and a trail that no longer verifies is
reported before anything else on the page is believed.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import activity_log  # noqa: E402
import audit_log  # noqa: E402

OK = {"state": "ok", "entries": 3, "broken_at": None, "carried": False, "reason": ""}
BROKEN = {"state": "broken", "entries": 2, "broken_at": 3, "carried": False,
          "reason": "Entry 3 was changed after it was written"}
UNKNOWN = {"state": "unknown", "entries": 0, "broken_at": None, "carried": False,
           "reason": "No audit trail is recorded on this machine yet"}


def entry(seq, action="file.trash", **details):
    return {"seq": seq, "at": "2026-01-02T03:0{}:00Z".format(seq),
            "action": action, "details": details,
            "prev": "0" * 64, "digest": "0" * 64}


class Words(unittest.TestCase):
    def test_a_language_is_one_of_the_two_it_has(self):
        self.assertEqual(activity_log.words("ar")["title"], "سجل النشاط")
        with self.assertRaises(ValueError):
            activity_log.words("de")

    def test_every_word_the_page_needs_exists_in_both_languages(self):
        for language in activity_log.LABELS:
            said = activity_log.words(language)
            for key in ("title", "empty", "source", "chain_ok", "chain_broken",
                        "chain_unknown", "count", "count_one", "no_detail", "limit_note"):
                self.assertTrue(said[key].strip(), (language, key))


class Details(unittest.TestCase):
    def test_no_details_is_an_empty_line_not_an_invented_one(self):
        self.assertEqual(activity_log.detail_of(None), "")
        self.assertEqual(activity_log.detail_of({}), "")

    def test_details_are_read_in_a_stable_order(self):
        self.assertEqual(activity_log.detail_of({"path": "/tmp/a", "size": 3}),
                         "path /tmp/a · size 3")

    def test_a_long_detail_is_cut_once_and_marked(self):
        text = activity_log.detail_of({"path": "/tmp/" + "x" * 400})
        self.assertLessEqual(len(text), activity_log.MAX_DETAIL)
        self.assertTrue(text.endswith("…"))

    def test_newlines_do_not_break_the_row(self):
        self.assertEqual(activity_log.detail_of({"note": "a\nb"}), "note a b")


class Rows(unittest.TestCase):
    def test_the_newest_entry_is_first(self):
        shown = activity_log.rows([entry(1), entry(2), entry(3)], "en")
        self.assertEqual([row["seq"] for row in shown], [3, 2, 1])

    def test_the_limit_keeps_the_newest_not_the_oldest(self):
        shown = activity_log.rows([entry(index) for index in range(1, 11)], "en", limit=3)
        self.assertEqual([row["seq"] for row in shown], [10, 9, 8])

    def test_a_limit_is_a_whole_number_above_zero(self):
        for bad in (0, -1, 2.5, "5"):
            with self.assertRaises(ValueError):
                activity_log.rows([], "en", limit=bad)

    def test_entries_are_a_list(self):
        with self.assertRaises(ValueError):
            activity_log.rows({"seq": 1})

    def test_a_row_that_is_not_a_mapping_is_skipped_not_drawn(self):
        shown = activity_log.rows([entry(1), "junk", entry(2)], "en")
        self.assertEqual([row["seq"] for row in shown], [2, 1])

    def test_an_entry_without_details_still_reads(self):
        shown = activity_log.rows([entry(1)], "en")
        self.assertEqual(shown[0]["detail"], "-")
        self.assertEqual(shown[0]["action"], "file.trash")


class Chain(unittest.TestCase):
    def test_a_sound_trail_says_so_with_its_count(self):
        self.assertEqual(activity_log.screen([], OK, "en")["chain_line"],
                         "The trail verifies: 3 entries, each linked to the one before it.")
        self.assertEqual(activity_log.screen([], OK, "ar")["chain_line"],
                         "السجل سليم: 3 قيد، كل واحد مربوط باللي قبله.")

    def test_a_broken_trail_says_where_it_broke(self):
        screen = activity_log.screen([entry(1)], BROKEN, "en")
        self.assertEqual(screen["chain_state"], "broken")
        self.assertIn("changed after it was written", screen["chain_line"])

    def test_no_trail_is_its_own_answer_not_a_pass(self):
        screen = activity_log.screen([], UNKNOWN, "en")
        self.assertEqual(screen["chain_state"], "unknown")
        self.assertEqual(screen["chain_line"], "There is no trail to check yet.")

    def test_a_state_the_page_does_not_know_is_refused(self):
        with self.assertRaises(ValueError):
            activity_log.screen([], {"state": "fine"}, "en")
        with self.assertRaises(ValueError):
            activity_log.screen([], "ok", "en")


class ScreenTests(unittest.TestCase):
    def test_an_empty_trail_says_it_is_empty(self):
        screen = activity_log.screen([], UNKNOWN, "en")
        self.assertEqual(screen["rows"], [])
        self.assertEqual(screen["empty_line"], "Nothing has been recorded on this machine yet.")
        self.assertEqual(screen["count_line"], "0 entries")

    def test_the_arabic_count_is_a_plural_from_three_up(self):
        entries = [entry(index) for index in range(1, 5)]
        self.assertEqual(activity_log.screen(entries, OK, "ar")["count_line"], "4 قيود")

    def test_one_entry_is_a_sentence_not_a_plural(self):
        self.assertEqual(activity_log.screen([entry(1)], OK, "en")["count_line"], "One entry")
        self.assertEqual(activity_log.screen([entry(1)], OK, "ar")["count_line"], "قيد واحد")

    def test_a_cut_list_says_how_much_it_left_out(self):
        screen = activity_log.screen([entry(index) for index in range(1, 6)], OK, "en", limit=2)
        self.assertEqual(screen["count_line"], "Showing the newest 2 of 5.")
        self.assertEqual(len(screen["rows"]), 2)

    def test_the_page_says_where_the_entries_came_from(self):
        self.assertEqual(activity_log.screen([], OK, "en")["source"],
                         "Read from the append-only trail on this machine, newest first.")


class RealTrail(unittest.TestCase):
    """The page reads the module that owns the trail, not a list of its own."""

    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="abo-rawya-activity-")
        self._old = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self.state

    def tearDown(self):
        if self._old is None:
            os.environ.pop("XDG_STATE_HOME", None)
        else:
            os.environ["XDG_STATE_HOME"] = self._old

    def test_what_the_trail_recorded_is_what_the_page_shows(self):
        audit_log.record("file.trash", path="/home/sandbox/notes.txt")
        audit_log.record("consent.grant", app="player")
        screen = activity_log.screen(language="en")
        self.assertEqual(screen["total"], 2)
        self.assertEqual(screen["rows"][0]["action"], "consent.grant")
        self.assertIn("path /home/sandbox/notes.txt", screen["rows"][1]["detail"])
        self.assertEqual(screen["chain_state"], "ok")
        self.assertEqual(screen["empty_line"], "")

    def test_a_machine_with_no_trail_says_so(self):
        screen = activity_log.screen(language="ar")
        self.assertEqual(screen["total"], 0)
        self.assertEqual(screen["chain_state"], "unknown")
        self.assertEqual(screen["empty_line"], "لسه مفيش حاجة اتسجلت على الجهاز ده.")


if __name__ == "__main__":
    unittest.main()
