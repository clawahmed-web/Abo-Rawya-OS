"""The navigation log must never break the desktop it is measuring.

Logging is a diagnostic, so a full disk, a read-only home or a corrupt entry has
to end in a missing line, never in an exception on the user's screen.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import navlog  # noqa: E402


class NavlogTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self._dir.name
        self.addCleanup(self._restore)

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_STATE_HOME", None)
        else:
            os.environ["XDG_STATE_HOME"] = self._previous

    def test_a_record_is_one_json_line_under_the_state_directory(self):
        self.assertTrue(navlog.record("settings", 91.5))
        path = navlog.log_path()
        self.assertTrue(str(path).startswith(self._dir.name))
        lines = path.read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 1)
        row = json.loads(lines[0])
        self.assertEqual(row["action"], "settings")
        self.assertEqual(row["ms"], 91.5)
        self.assertIn("at", row)

    def test_extra_facts_are_kept_with_the_line(self):
        navlog.record("hub launch Files", 12.0, program="dolphin")
        row = json.loads(navlog.log_path().read_text(encoding="utf-8").strip())
        self.assertEqual(row["program"], "dolphin")

    def test_the_log_rotates_instead_of_growing_forever(self):
        path = navlog.log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x" * (navlog.MAX_BYTES + 10), encoding="utf-8")
        self.assertTrue(navlog.record("after-rotation", 5.0))
        self.assertTrue(path.with_suffix(".log.old").exists())
        self.assertIn("after-rotation", path.read_text(encoding="utf-8"))

    def test_an_unwritable_location_returns_false_and_raises_nothing(self):
        with mock.patch.object(navlog, "log_path", return_value=Path("/proc/nope/navigation.log")):
            self.assertFalse(navlog.record("settings", 1.0))
            self.assertFalse(navlog.since_start("settings"))

    def test_since_start_measures_from_process_start(self):
        navlog.since_start("hub")
        row = json.loads(navlog.log_path().read_text(encoding="utf-8").strip())
        self.assertGreaterEqual(row["ms"], 0.0)
        self.assertEqual(row["action"], "hub")

    def test_watch_logs_the_first_show_only(self):
        class Window:
            def __init__(self):
                self.shown = 0

            def showEvent(self, event):
                self.shown += 1

        window = navlog.watch(Window())
        window.showEvent(None)
        window.showEvent(None)
        lines = navlog.log_path().read_text(encoding="utf-8").strip().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(window.shown, 2, "the window's own handler must still run")


if __name__ == "__main__":
    unittest.main()
