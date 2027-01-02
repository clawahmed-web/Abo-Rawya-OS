"""The page's scroll handle: on the card, following the page, and only when it is needed.

The native scroll bar painted its slot from the palette, and the slot fell in the
strip between the card's rounded edge and its content, where it read as a groove cut
into the glass. The handle is drawn on the card instead, a few pixels inside the edge.
"""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya")
if LIB not in sys.path:
    sys.path.insert(0, LIB)

try:  # the source-only review jobs have no Qt, and a missing import is not a failure
    from PyQt6.QtCore import QPoint  # noqa: E402
    from PyQt6.QtWidgets import QApplication, QScrollArea  # noqa: E402
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest(f"PyQt6 is required for this module: {exc}")

import hub_shell  # noqa: E402

APP = QApplication.instance() or QApplication([])


def shell_at(height, page="page:backup", language="ar"):
    shell = hub_shell.Shell()
    shell.resize(1336, height)
    shell.choose(page)
    shell.show()
    for _ in range(40):
        APP.processEvents()
    return shell


class TheHandleLiesOnTheCard(unittest.TestCase):
    def test_the_handle_sits_inside_the_card_and_not_on_its_edge(self):
        shell = shell_at(600)
        area = shell.panel.findChild(QScrollArea)
        handle = area.handle
        self.assertTrue(handle.isVisible())
        card = area.mapTo(shell, QPoint(0, 0))
        spot = handle.mapTo(shell, QPoint(0, 0))
        self.assertGreaterEqual(spot.x(), card.x() + 4)
        self.assertLessEqual(spot.x() + handle.width(), card.x() + area.width() - 4)
        self.assertGreater(handle.height(), 20)
        self.assertGreater(handle.width(), 4)
        shell.close()

    def test_the_native_bar_is_not_shown(self):
        shell = shell_at(600)
        area = shell.panel.findChild(QScrollArea)
        self.assertFalse(area.verticalScrollBar().isVisible())
        shell.close()

    def test_the_handle_moves_with_the_page(self):
        shell = shell_at(600)
        area = shell.panel.findChild(QScrollArea)
        bar = area.verticalScrollBar()
        self.assertGreater(bar.maximum(), 0)
        bar.setValue(0)
        top = area.handle.mapTo(shell, QPoint(0, 0)).y()
        bar.setValue(bar.maximum())
        bottom = area.handle.mapTo(shell, QPoint(0, 0)).y()
        self.assertGreater(bottom, top)
        shell.close()

    def test_a_page_that_fits_has_no_handle(self):
        shell = shell_at(2400)
        area = shell.panel.findChild(QScrollArea)
        self.assertEqual(area.verticalScrollBar().maximum(), 0)
        self.assertFalse(area.handle.isVisible())
        shell.close()


if __name__ == "__main__":
    unittest.main()
