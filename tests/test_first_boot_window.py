"""The first start has a window of its own, and it is the setup page inside it."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import first_boot  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import first_boot_ui  # noqa: E402
import first_boot_window  # noqa: E402

app = QApplication.instance() or QApplication([])


class Window(unittest.TestCase):
    def test_the_window_holds_the_questions_and_answers_for_them(self):
        setup = first_boot.Setup({})
        window = first_boot_window.build(setup, language="ar")
        try:
            self.assertIsInstance(window.page, first_boot_ui.FirstBootPage)
            self.assertIs(window.page.setup, setup)
        finally:
            window.close()

    def test_the_finish_callback_is_the_one_the_page_calls(self):
        called = []
        setup = first_boot.Setup({})
        window = first_boot_window.build(setup, language="en",
                                         on_finish=lambda: called.append(True))
        try:
            self.assertIsNotNone(window.page.on_finish)
            window.page.on_finish()
            self.assertEqual(called, [True])
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()


class AShortScreenScrolls(unittest.TestCase):
    def test_the_questions_scroll_instead_of_being_cut(self):
        import first_boot
        setup = first_boot.Setup()
        setup.answer("language", "ar")
        window = first_boot_window.build(setup, language="ar")
        # The region question is the tallest one: it carries a field under the line.
        window.page.refresh()
        window.resize(1100, 300)
        window.show()
        for _ in range(30):
            app.processEvents()
        area = window.area
        self.assertLessEqual(window.minimumSizeHint().height(), 300)
        self.assertGreater(area.verticalScrollBar().maximum(), 0)
        area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
        for _ in range(10):
            app.processEvents()
        card = window.card
        bottom = card.mapTo(area.viewport(), card.rect().bottomLeft()).y()
        self.assertLessEqual(bottom, area.viewport().height() + 1)
        window.close()
