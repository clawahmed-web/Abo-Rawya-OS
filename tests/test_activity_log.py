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

import datetime  # noqa: E402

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


class Words2(unittest.TestCase):
    """The Arabic page says its action names and its keys in Arabic."""

    def test_an_action_is_named_in_the_language_of_the_page(self):
        self.assertEqual(activity_log.action_name("file.trash", "ar"), "نقل لسلة المهملات")
        self.assertEqual(activity_log.action_name("file.trash", "en"), "file.trash")

    def test_an_action_nobody_named_is_shown_as_recorded(self):
        # A made-up translation would hide which action the trail really holds.
        self.assertEqual(activity_log.action_name("vm.snapshot", "ar"), "vm.snapshot")

    def test_the_detail_keys_follow_the_language_and_the_values_do_not(self):
        details = {"path": "/home/sandbox/notes.txt", "source": "apt"}
        self.assertEqual(activity_log.detail_of(details, "ar").replace("\u2066", "").replace("\u2069", ""),
                         "المسار /home/sandbox/notes.txt · المصدر apt")
        self.assertEqual(activity_log.detail_of(details, "en"),
                         "path /home/sandbox/notes.txt · source apt")

    def test_every_value_is_pinned_to_its_own_direction_in_arabic(self):
        # Without this, a path starting with "/" is drawn with the slash at the end.
        details = {"path": "/home/sandbox/Downloads/old-notes.txt", "source": "apt"}
        shown = activity_log.detail_of(details, "ar")
        self.assertIn("\u2066/home/sandbox/Downloads/old-notes.txt\u2069", shown)
        self.assertIn("\u2066apt\u2069", shown)

    def test_english_values_are_not_wrapped(self):
        self.assertNotIn("\u2066", activity_log.detail_of({"path": "/tmp/a"}, "en"))

    def test_an_unknown_key_is_shown_as_recorded(self):
        self.assertEqual(activity_log.detail_of({"trace": 7}, "ar").replace("\u2066", "").replace("\u2069", ""),
                         "trace 7")


class TimeTests(unittest.TestCase):
    """A row says the time on the clock, not the trail's UTC stamp."""

    def test_the_stamp_is_read_as_local_time_without_the_z(self):
        shown = activity_log.display_time("2027-01-01T23:20:41Z", "en")
        self.assertNotIn("T", shown)
        self.assertNotIn("Z", shown)
        self.assertTrue(shown.endswith("AM") or shown.endswith("PM"), shown)
        local = datetime.datetime.strptime("2027-01-01T23:20:41Z",
                                           "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc).astimezone()
        self.assertIn("{}:20".format(local.hour % 12 or 12), shown)

    def test_arabic_uses_the_arabic_month_and_the_arabic_clock_word(self):
        shown = activity_log.display_time("2027-01-01T23:20:41Z", "ar")
        self.assertIn("يناير", shown)
        self.assertTrue(shown.endswith("ص") or shown.endswith("م"), shown)
        self.assertNotIn("Z", shown)

    def test_a_stamp_that_cannot_be_read_is_shown_as_it_was_written(self):
        self.assertEqual(activity_log.display_time("not a time", "en"), "not a time")
        self.assertEqual(activity_log.display_time(None, "en"), "")

    def test_the_row_keeps_the_raw_stamp_for_the_tooltip(self):
        shown = activity_log.rows([entry(1)], "ar")[0]
        self.assertEqual(shown["at_raw"], "2026-01-02T03:01:00Z")
        self.assertNotIn("Z", shown["at"])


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
                         "السجل سليم: 3 قيود، كل واحد مربوط باللي قبله.")

    def test_a_sound_trail_of_one_entry_is_not_a_plural(self):
        one = {"state": "ok", "entries": 1, "broken_at": None, "carried": False, "reason": ""}
        self.assertEqual(activity_log.screen([], one, "en")["chain_line"],
                         "The trail verifies: one entry.")
        self.assertEqual(activity_log.screen([], one, "ar")["chain_line"],
                         "السجل سليم: قيد واحد.")

    def test_every_arabic_count_range_gets_its_own_form(self):
        # Arabic has a form per range: none, one, two, three to ten, then the
        # singular again. "11 قيود" is wrong in a way every reader sees.
        expected = {0: "مفيش قيود", 1: "قيد واحد", 2: "قيدين", 3: "3 قيود",
                    4: "4 قيود", 10: "10 قيود", 11: "11 قيدًا", 100: "100 قيدًا"}
        for count, phrase in expected.items():
            self.assertEqual(activity_log.counted(count, "ar"), phrase)
            verdict = {"state": "ok", "entries": count, "broken_at": None,
                       "carried": False, "reason": ""}
            self.assertIn(phrase, activity_log.screen([], verdict, "ar")["chain_line"])

    def test_english_counts_say_none_one_and_many(self):
        self.assertEqual(activity_log.counted(0, "en"), "No entries")
        self.assertEqual(activity_log.counted(1, "en"), "One entry")
        self.assertEqual(activity_log.counted(2, "en"), "Two entries")
        self.assertEqual(activity_log.counted(11, "en"), "11 entries")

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
        self.assertEqual(screen["count_line"], "No entries")

    def test_the_arabic_count_is_a_plural_from_three_up(self):
        entries = [entry(index) for index in range(1, 5)]
        self.assertEqual(activity_log.screen(entries, OK, "ar")["count_line"], "4 قيود")

    def test_the_count_line_uses_the_same_ranges(self):
        for count, phrase in ((1, "قيد واحد"), (2, "قيدين"), (11, "11 قيدًا")):
            entries = [entry(index) for index in range(1, count + 1)]
            self.assertEqual(activity_log.screen(entries, OK, "ar")["count_line"], phrase)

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
