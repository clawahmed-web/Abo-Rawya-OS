"""The island never grows wider than the window, at any window size."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])

WIDTHS = (1024, 1280, 1440, 1680)


class Fits(unittest.TestCase):
    def _shell(self, width):
        import hub_shell
        shell = hub_shell.Shell()
        shell.resize(width, 800)
        shell.show()
        app.processEvents()
        return shell

    def test_the_bar_stays_inside_the_window_at_every_width(self):
        for width in WIDTHS:
            shell = self._shell(width)
            bar = shell.bar
            self.assertLessEqual(bar.x() + bar.width(), shell.width(),
                                 "the bar runs past the window at {}".format(width))
            self.assertGreaterEqual(bar.x(), 0, "the bar starts off-screen at {}".format(width))
            shell.close()

    def test_a_clock_that_grows_does_not_push_the_bar_past_the_edge(self):
        # The clock is the last thing on the bar and the first thing lost: a longer
        # clock must cost a capsule, never the edge of the bar.
        shell = self._shell(1024)
        bar = shell.bar
        before = bar.width()
        bar.row.set_clock("Saturday 28 · 11:59 PM")
        bar._place()
        self.assertLessEqual(bar.x() + bar.width(), shell.width())
        self.assertLessEqual(bar.width(), before)
        shell.close()

    def test_a_wider_bar_keeps_itself_centred(self):
        # A bar that grows after the window placed it used to stay where it was,
        # and the end that fell outside was the clock.
        shell = self._shell(1280)
        bar = shell.bar
        bar.row.set_clock("Saturday 28 · 11:59 PM")
        bar._place()
        self.assertLessEqual(abs(bar.x() - (shell.width() - bar.width()) // 2), 1)
        self.assertLessEqual(bar.x() + bar.width(), shell.width())
        shell.close()

    def test_a_narrow_window_still_keeps_the_core_capsules(self):
        shell = self._shell(1024)
        self.assertGreaterEqual(len(shell.bar.row.pills), 3)
        shell.close()


if __name__ == "__main__":
    unittest.main()
