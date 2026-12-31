"""A file dropped on the mascot goes through the drop policy, not around it."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import QMimeData, QUrl
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import drop_consent  # noqa: E402
import mascot  # noqa: E402
import mascot_drop  # noqa: E402

app = QApplication.instance() or QApplication([])


class FakeDrop:
    """A drop carrying one local file, like the one Qt hands the widget."""

    def __init__(self, path):
        self._mime = QMimeData()
        self._mime.setUrls([QUrl.fromLocalFile(str(path))])
        self.accepted = False

    def mimeData(self):
        return self._mime

    def acceptProposedAction(self):
        self.accepted = True


class FakeMessageBox:
    """Records the question and answers with whichever button the test picks."""

    asked = []
    chosen = None
    ButtonRole = mascot.QMessageBox.ButtonRole
    StandardButton = mascot.QMessageBox.StandardButton

    def __init__(self, parent=None):
        self.buttons = {}
        self.title = self.text = self.informative = ""
        FakeMessageBox.asked.append(self)

    def setWindowTitle(self, value):
        self.title = value

    def setText(self, value):
        self.text = value

    def setInformativeText(self, value):
        self.informative = value

    def addButton(self, label, role=None):
        button = "button:" + str(label)
        self.buttons[str(label)] = button
        return button

    def exec(self):
        return 0

    def clickedButton(self):
        return self.buttons.get(FakeMessageBox.chosen)


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.previous_config = os.environ.get("XDG_CONFIG_HOME")
        self.previous_state = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_CONFIG_HOME"] = self.dir.name
        os.environ["XDG_STATE_HOME"] = self.dir.name
        self.addCleanup(self._restore_env)

        self.companion = mascot.Mascot()
        self.companion.timer.stop()
        self.addCleanup(self.companion.close)

        self.actions = []
        self.spoken = []
        self.companion.perform_file_action = self._record
        self.companion.show_feedback = lambda mood, message: self.spoken.append((mood, message))

        self.file = Path(self.dir.name) / "notes.txt"
        self.file.write_bytes(b"hello")

        self.previous_box = mascot.QMessageBox
        mascot.QMessageBox = FakeMessageBox
        self.addCleanup(lambda: setattr(mascot, "QMessageBox", self.previous_box))
        FakeMessageBox.asked = []
        FakeMessageBox.chosen = None

    def _restore_env(self):
        for key, value in (("XDG_CONFIG_HOME", self.previous_config),
                           ("XDG_STATE_HOME", self.previous_state)):
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _record(self, action, path):
        self.actions.append((action, path))
        return True

    def test_the_dialog_asks_with_the_policy_line(self):
        FakeMessageBox.chosen = "Read locally"
        drop = FakeDrop(self.file)
        self.companion.dropEvent(drop)
        self.assertTrue(drop.accepted)
        self.assertEqual(len(FakeMessageBox.asked), 1)
        self.assertEqual(FakeMessageBox.asked[0].informative, mascot_drop.PREVIEW_ONLY)

    def test_a_yes_to_read_goes_through_the_policy_and_says_so(self):
        FakeMessageBox.chosen = "Read locally"
        self.companion.dropEvent(FakeDrop(self.file))
        self.assertEqual(self.actions, [("read", str(self.file))])
        self.assertEqual(self.spoken[-1], ("reading", mascot_drop.READ_YES))

    def test_moving_to_the_bin_says_it_can_come_back(self):
        FakeMessageBox.chosen = "Move to reversible trash"
        self.companion.dropEvent(FakeDrop(self.file))
        self.assertEqual(self.actions, [("trash", str(self.file))])
        mood, message = self.spoken[-1]
        self.assertEqual(mood, "busy")
        self.assertIn(str(drop_consent.TRASH_DAYS), message)

    def test_cancelling_touches_nothing_and_says_the_file_was_only_shown(self):
        FakeMessageBox.chosen = "Cancel"
        self.companion.dropEvent(FakeDrop(self.file))
        self.assertEqual(self.actions, [])
        self.assertEqual(self.spoken[-1], ("surprised", mascot_drop.PREVIEW_ONLY))

    def test_a_path_the_policy_refuses_never_reaches_a_window(self):
        self.assertFalse(self.companion.handle_dropped_file("notes.txt", "read"))
        self.assertFalse(self.companion.handle_dropped_file("notes.txt", "trash"))
        self.assertEqual(self.actions, [])
        self.assertIn("notes.txt", self.spoken[-1][1])

    def test_every_policy_mood_has_a_widget_mood_the_widget_accepts(self):
        self.assertEqual(set(mascot.DROP_MOODS),
                         {mascot_drop.MOOD_PREVIEW, mascot_drop.MOOD_READ,
                          mascot_drop.MOOD_DELETE, mascot_drop.MOOD_REFUSED})
        for mood in mascot.DROP_MOODS.values():
            self.companion.state.set_mood(mood)

    def test_a_drop_that_is_not_a_file_is_ignored_before_the_dialog(self):
        drop = FakeDrop(self.file)
        drop._mime = QMimeData()
        drop._mime.setUrls([QUrl("https://example.com/page")])
        self.companion.dropEvent(drop)
        self.assertFalse(drop.accepted)
        self.assertEqual(FakeMessageBox.asked, [])


if __name__ == "__main__":
    unittest.main()
