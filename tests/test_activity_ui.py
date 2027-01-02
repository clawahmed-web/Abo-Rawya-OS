"""The activity page draws the real entries and puts the trail's verdict first."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import activity_log  # noqa: E402
import audit_log  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import activity_ui  # noqa: E402

app = QApplication.instance() or QApplication([])

OK = {"state": "ok", "entries": 2, "broken_at": None, "carried": False, "reason": ""}
BROKEN = {"state": "broken", "entries": 1, "broken_at": 2, "carried": False,
          "reason": "Entry 2 was changed after it was written"}


def entry(seq, action="file.trash", **details):
    return {"seq": seq, "at": "2026-01-02T03:0{}:00Z".format(seq),
            "action": action, "details": details}


class Page(unittest.TestCase):
    def build(self, entries=None, verification=OK, language="en", limit=100):
        screen = activity_log.screen(entries or [], verification, language, limit)
        return activity_ui.build(screen, language=language)

    def test_a_screen_is_needed(self):
        for bad in (None, [], "log"):
            with self.assertRaises(ValueError):
                activity_ui.build(bad)

    def test_each_entry_is_a_card_with_its_action_and_its_time(self):
        page = self.build([entry(1, "consent.grant", app="player"),
                           entry(2, "file.trash", path="/home/sandbox/a.txt")])
        self.assertEqual(len(page.rows), 2)
        self.assertEqual(page.rows[0].action.text(), "file.trash")
        self.assertNotIn("Z", page.rows[0].when.text())
        self.assertEqual(page.rows[0].when.toolTip(), "2026-01-02T03:02:00Z")
        self.assertEqual(page.rows[0].detail.text(), "path /home/sandbox/a.txt")
        self.assertEqual(page.rows[1].detail.text(), "app player")

    def test_an_empty_trail_draws_the_sentence_and_no_cards(self):
        page = self.build([], {"state": "unknown", "entries": 0, "broken_at": None,
                               "carried": False, "reason": "none"})
        self.assertEqual(page.rows, [])
        self.assertEqual(page.empty.text(),
                         "Nothing has been recorded on this machine yet.")

    def test_a_broken_trail_is_not_drawn_as_a_quiet_note(self):
        page = self.build([entry(1)], BROKEN)
        self.assertIn("does not verify", page.chain.text())
        self.assertEqual(page.chain.objectName(), "Value")

    def test_a_sound_trail_is_a_muted_line(self):
        page = self.build([entry(1)], OK)
        self.assertEqual(page.chain.objectName(), "Muted")

    def test_the_page_speaks_the_language_it_was_given(self):
        page = self.build([entry(1)], OK, language="ar")
        self.assertEqual(page.title.text(), "سجل النشاط")
        self.assertEqual(page.rows[0].action.text(), "نقل لسلة المهملات")
        self.assertEqual(page.rows[0].action.toolTip(), "file.trash")
        self.assertEqual(page.source.text(), "بيتقري من السجل اللي بيتراكم على الجهاز ده، الأحدث الأول.")

    def test_a_newer_trail_replaces_the_cards_instead_of_stacking_them(self):
        page = self.build([entry(1)])
        self.assertEqual(len(page.rows), 1)
        page.update_screen(activity_log.screen([entry(1), entry(2)], OK, "en"))
        self.assertEqual(len(page.rows), 2)
        self.assertEqual(page.count.text(), "Two entries")


class RealTrail(unittest.TestCase):
    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="abo-rawya-activity-ui-")
        self._old = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self.state

    def tearDown(self):
        if self._old is None:
            os.environ.pop("XDG_STATE_HOME", None)
        else:
            os.environ["XDG_STATE_HOME"] = self._old

    def test_what_the_trail_recorded_is_drawn(self):
        audit_log.record("file.trash", path="/home/sandbox/notes.txt")
        page = activity_ui.build(activity_log.screen(language="en"), language="en")
        self.assertEqual(len(page.rows), 1)
        self.assertEqual(page.rows[0].action.text(), "file.trash")
        self.assertIn("notes.txt", page.rows[0].detail.text())


if __name__ == "__main__":
    unittest.main()
