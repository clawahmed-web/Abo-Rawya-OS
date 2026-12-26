"""Dropping something on the island starts a transfer the island then shows."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import QMimeData, QUrl
    from PyQt6.QtWidgets import QApplication, QWidget
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import island_tasks  # noqa: E402
from bubble import Island  # noqa: E402

app = QApplication.instance() or QApplication([])


class FakeDrop:
    def __init__(self, urls):
        self._mime = QMimeData()
        self._mime.setUrls([QUrl.fromLocalFile(str(path)) for path in urls])
        self.accepted = False

    def mimeData(self):
        return self._mime

    def acceptProposedAction(self):
        self.accepted = True

    def ignore(self):
        self.accepted = False


class SilentCompanion:
    """Records what the island asks the companion to say."""

    def __init__(self):
        self.spoken = []
        self.nutrition = type("Nutrition", (), {"fullness": 50.0, "basket": 2,
                                                "label": "Fullness 50%"})()

    def show_feedback(self, mood, message):
        self.spoken.append((mood, message))


class IslandDropTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.previous = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self.dir.name
        self.addCleanup(lambda: os.environ.__setitem__("XDG_STATE_HOME", self.previous)
                        if self.previous else os.environ.pop("XDG_STATE_HOME", None))
        self.downloads = Path(self.dir.name) / "Downloads"
        self.previous_downloads = os.environ.get("XDG_DOWNLOAD_DIR")
        os.environ["XDG_DOWNLOAD_DIR"] = str(self.downloads)
        self.addCleanup(lambda: os.environ.__setitem__("XDG_DOWNLOAD_DIR", self.previous_downloads)
                        if self.previous_downloads else os.environ.pop("XDG_DOWNLOAD_DIR", None))
        self.store = island_tasks.store_path()

    def test_dropping_a_file_starts_a_transfer(self):
        source = Path(self.dir.name) / "notes.txt"
        source.write_bytes(b"hello island")
        island = Island()
        try:
            drop = FakeDrop([source])
            island.dropEvent(drop)
            self.assertTrue(drop.accepted)
            tasks = island_tasks.load(self.store)
            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0]["label"], "notes.txt")
            deadline = time.time() + 5
            while time.time() < deadline and island_tasks.load(self.store)[0]["state"] == "running":
                time.sleep(0.05)
            finished = island_tasks.load(self.store)[0]
            self.assertEqual(finished["state"], "done")
            self.assertEqual((self.downloads / "notes.txt").read_bytes(), b"hello island")
            island.refresh_tasks()
            self.assertIn(finished["id"], island.task_rows)
            self.assertTrue(island.tasks_box.isVisible() or island.shape == "expanded")
        finally:
            island.close()

    def test_a_finished_task_makes_the_companion_speak(self):
        source = Path(self.dir.name) / "build.log"
        source.write_bytes(b"done")
        companion = SilentCompanion()
        island = Island(mascot=companion)
        try:
            island.dropEvent(FakeDrop([source]))
            deadline = time.time() + 5
            while time.time() < deadline and not companion.spoken:
                island.refresh_tasks()
                time.sleep(0.05)
            self.assertTrue(companion.spoken, "the companion never announced the finished task")
            mood, message = companion.spoken[0]
            self.assertEqual(mood, "happy")
            self.assertIn("build.log", message)
        finally:
            island.close()

    def test_a_second_drop_does_not_re_announce_the_first(self):
        first = Path(self.dir.name) / "one.txt"
        first.write_bytes(b"1")
        second = Path(self.dir.name) / "two.txt"
        second.write_bytes(b"2")
        companion = SilentCompanion()
        island = Island(mascot=companion)
        try:
            island.dropEvent(FakeDrop([first]))
            deadline = time.time() + 5
            while time.time() < deadline and not companion.spoken:
                island.refresh_tasks()
                time.sleep(0.05)
            announced = len(companion.spoken)
            island.dropEvent(FakeDrop([second]))
            deadline = time.time() + 5
            while time.time() < deadline and len(companion.spoken) == announced:
                island.refresh_tasks()
                time.sleep(0.05)
            self.assertEqual(len(companion.spoken), announced + 1)
        finally:
            island.close()

    def test_a_drop_with_nothing_in_it_is_ignored(self):
        island = Island()
        try:
            drop = FakeDrop([])
            island.dropEvent(drop)
            self.assertFalse(drop.accepted)
            self.assertEqual(island_tasks.load(self.store), [])
        finally:
            island.close()

    def test_keyboard_opens_and_closes_the_island(self):
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QKeyEvent

        island = Island()
        try:
            self.assertTrue(island.focusPolicy() & Qt.FocusPolicy.StrongFocus)
            island.keyPressEvent(QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Space,
                                           Qt.KeyboardModifier.NoModifier))
            self.assertEqual(island.shape, "expanded")
            island.keyPressEvent(QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape,
                                           Qt.KeyboardModifier.NoModifier))
            self.assertEqual(island.shape, "collapsed")
        finally:
            island.close()

class IslandWindowTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.previous = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self.dir.name
        self.addCleanup(lambda: os.environ.__setitem__("XDG_STATE_HOME", self.previous)
                        if self.previous else os.environ.pop("XDG_STATE_HOME", None))
        self.store = island_tasks.store_path()

    def test_a_window_resting_on_the_island_is_tracked_until_it_closes(self):
        import island_windows
        from unittest.mock import patch

        resting = {"id": "42", "title": "Build the image", "x": 0, "y": 0,
                   "w": 600, "h": 400, "visible": True}
        state = {"windows": [resting]}
        companion = SilentCompanion()
        island = Island(mascot=companion, window_provider=lambda: list(state["windows"]))
        try:
            with patch.object(island_windows, "DWELL_SECONDS", 0):
                island.poll_windows()
            tasks = island_tasks.load(self.store)
            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0]["label"], "Build the image")
            self.assertEqual(tasks[0]["kind"], "window")
            self.assertEqual(tasks[0]["state"], "running")

            state["windows"] = []
            island.poll_windows()
            island.refresh_tasks()
            finished = island_tasks.load(self.store)[0]
            self.assertEqual(finished["state"], "done")
            self.assertTrue(companion.spoken, "closing the window should make the companion speak")
            self.assertIn("Build the image", companion.spoken[0][1])
        finally:
            island.close()

    def test_a_window_that_never_touches_the_island_is_ignored(self):
        away = {"id": "43", "title": "Elsewhere", "x": 900, "y": 700,
                "w": 600, "h": 400, "visible": True}
        island = Island(window_provider=lambda: [away])
        try:
            island.poll_windows()
            self.assertEqual(island_tasks.load(self.store), [])
        finally:
            island.close()

class FakeCompanion(QWidget):
    """Just enough of the companion for the island to move it around."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(96, 96)
        self.state = type("State", (), {"paused": True, "x": 0.0, "y": 0.0})()
        self.nutrition = type("Nutrition", (), {"fullness": 40.0, "basket": 1,
                                                "label": "Fullness 40%"})()
        self.spoken = []

    def show_feedback(self, mood, message):
        self.spoken.append((mood, message))


class DetachTests(unittest.TestCase):
    def test_sending_the_companion_out_leaves_it_awake_and_on_screen(self):
        companion = FakeCompanion()
        island = Island(mascot=companion)
        try:
            self.assertTrue(island.release_companion())
            self.assertFalse(companion.state.paused, "a companion on the screen keeps moving")
            self.assertTrue(companion.isVisible())
        finally:
            island.close()
            companion.close()

    def test_bringing_it_home_parks_it_on_the_island(self):
        companion = FakeCompanion()
        island = Island(mascot=companion)
        try:
            island.release_companion()
            self.assertTrue(island.recall())
            self.assertTrue(companion.state.paused)
            self.assertGreaterEqual(companion.y(), island.y())
        finally:
            island.close()
            companion.close()

    def test_the_portrait_can_be_dragged(self):
        companion = FakeCompanion()
        island = Island(mascot=companion)
        try:
            self.assertEqual(island.mascot_label.owner, island)
            self.assertTrue(island.mascot_label.toolTip())
        finally:
            island.close()
            companion.close()


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.previous = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self.dir.name
        self.addCleanup(lambda: os.environ.__setitem__("XDG_STATE_HOME", self.previous)
                        if self.previous else os.environ.pop("XDG_STATE_HOME", None))

    def test_a_shell_script_can_report_a_task(self):
        import contextlib
        import io

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            island_tasks.main(["add", "--label", "apt upgrade"])
        task_id = buffer.getvalue().strip()
        self.assertTrue(task_id)
        island_tasks.main(["update", task_id, "--progress", "0.4"])
        self.assertEqual(island_tasks.load()[0]["progress"], 0.4)
        island_tasks.main(["done", task_id])
        self.assertEqual(island_tasks.load()[0]["state"], "done")
        listing = io.StringIO()
        with contextlib.redirect_stdout(listing):
            island_tasks.main(["list"])
        self.assertIn("apt upgrade", listing.getvalue())

class PerchTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self.dir.name
        self.addCleanup(lambda: os.environ.__setitem__("XDG_CONFIG_HOME", self.previous)
                        if self.previous else os.environ.pop("XDG_CONFIG_HOME", None))

    def test_the_companion_sits_on_the_title_bar_under_it(self):
        import island_windows
        import mascot

        companion = mascot.Mascot()
        companion.timer.stop()
        try:
            island = Island(mascot=companion)
            companion.island = island
            companion.state.paused = False
            island.last_windows = [{"id": "1", "title": "Editor", "x": 0, "y": 300,
                                    "w": 900, "h": 400, "visible": True}]
            companion.move(100, 500)
            geometry = companion.screen().availableGeometry()
            self.assertTrue(companion.perch_on_window(geometry))
            self.assertEqual(companion.y(), 300 - companion.height() + island_windows.PERCH_OVERLAP)
        finally:
            companion.close()

    def test_a_paused_companion_does_not_perch(self):
        import mascot

        companion = mascot.Mascot()
        companion.timer.stop()
        try:
            island = Island(mascot=companion)
            companion.island = island
            companion.state.paused = True
            island.last_windows = [{"id": "1", "title": "Editor", "x": 0, "y": 300,
                                    "w": 900, "h": 400, "visible": True}]
            companion.move(100, 500)
            before = companion.y()
            self.assertFalse(companion.perch_on_window(companion.screen().availableGeometry()))
            self.assertEqual(companion.y(), before)
        finally:
            companion.close()


if __name__ == "__main__":
    unittest.main()
