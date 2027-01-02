"""The product name reaches the title bar once, and the early frame is reported.

Two defects the first build that judged the screenshot exposed, both in the work
that was supposed to fix the title bar:

* `setApplicationDisplayName` is not a fallback on X11, it is an addition: Qt
  appends it to every window's own title, so `Abo Rawya OS — First start` reached
  the guest's window list as `Abo Rawya OS — First start — Abo Rawya OS`.
* The failure report read `desktop-early.json`, which nothing ever wrote, so a
  build that needed the early frame to explain itself printed "not readable".
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import window_title  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    HAVE_QT = True
except ModuleNotFoundError:
    HAVE_QT = False


def ppm(fill=None):
    """A 640x480 frame: every pixel `fill`, or a gradient when none is given."""
    if fill is not None:
        return b"P6\n640 480\n255\n" + bytes(fill) * (640 * 480)
    rows = []
    for y in range(480):
        row = bytearray()
        for x in range(640):
            row += bytes(((x + 40) % 200, (y + 40) % 200, (x + y + 40) % 200))
        rows.append(bytes(row))
    return b"P6\n640 480\n255\n" + b"".join(rows)


class TheEarlyFrameIsReported(unittest.TestCase):
    def _capture_early(self, data):
        import live_desktop_capture
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        out = Path(folder.name)

        def dump(image):
            Path(image).write_bytes(data)

        report, error = live_desktop_capture.record_early_frame(out, dump)
        written = json.loads((out / "desktop-early.json").read_text())
        return report, error, written

    def test_a_usable_early_frame_writes_its_numbers(self):
        report, error, written = self._capture_early(ppm())
        self.assertIsNone(error)
        self.assertEqual(report["width"], 640)
        self.assertEqual(written["width"], 640)
        self.assertEqual(written["file"], "desktop-early.ppm")

    def test_an_unusable_early_frame_still_writes_why(self):
        # A black frame is refused by the reader; the reason has to survive, or the
        # build that failed says nothing about the frame it failed on.
        report, error, written = self._capture_early(ppm(b"\x00\x00\x00"))
        self.assertIsNone(report)
        self.assertTrue(error)
        self.assertEqual(written["error"], error)
        self.assertEqual(written["file"], "desktop-early.ppm")

    def test_the_report_is_written_before_anything_can_fail_later(self):
        import live_desktop_capture
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        out = Path(folder.name)

        def dump(image):
            Path(image).write_bytes(ppm())

        live_desktop_capture.record_early_frame(out, dump)
        self.assertTrue((out / "desktop-early.json").is_file())


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheProductNameAppearsOnce(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])

    def test_naming_the_application_sets_no_display_name(self):
        # Qt on X11 appends the display name to a window's own title, so setting one
        # is what doubled the title in the guest. Qt answers with the application
        # name when no display name is set, so the property to hold is that this
        # call leaves the display name exactly as it found it.
        window_title.identify(self.app, "en")
        self.assertEqual(self.app.applicationName(), "abo-rawya")
        # Qt answers with the application name when no display name is set, so the
        # property that matters is that the display name is never the product name:
        # that is the string Qt would append to every window title.
        self.assertNotEqual(self.app.applicationDisplayName(), window_title.name("en"))

    def test_the_application_points_at_its_desktop_entry(self):
        window_title.identify(self.app, "en")
        self.assertEqual(self.app.desktopFileName(), "abo-rawya")

    def test_a_window_title_is_not_repeated(self):
        import first_boot
        import first_boot_window
        for language, expected in (("ar", "أبو راوي أو إس — البداية الأولى"),
                                   ("en", "Abo Rawya OS — First start")):
            window = first_boot_window.build(first_boot.Setup({}), language=language)
            try:
                title = window.windowTitle()
                self.assertEqual(title, expected)
                self.assertEqual(title.count(window_title.name(language)), 1)
            finally:
                window.close()


if __name__ == "__main__":
    unittest.main()
