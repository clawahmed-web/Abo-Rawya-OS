"""The one decision a start makes: ask the questions, or open the hub."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import first_boot
import first_boot_gate
import first_boot_state

try:
    import PyQt6.QtWidgets  # noqa: F401
    HAVE_QT = True
except ImportError:
    HAVE_QT = False
NEEDS_QT = "PyQt6 is not installed on this runner"


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = Path(self.folder) / "first-boot.json"

    def finished(self):
        setup = first_boot.Setup({})
        for step, value in (("language", "ar"), ("region", "Africa/Cairo"),
                            ("keyboard", "ar"), ("network", "wifi"),
                            ("account", {"set": True}),
                            ("privacy", {"telemetry": False, "crash_reports": False})):
            setup.answer(step, value)
        return setup


class Decision(Base):
    def test_a_new_machine_is_asked_the_questions(self):
        self.assertTrue(first_boot_gate.needs_setup(self.path))

    def test_a_machine_that_finished_is_not_asked_again(self):
        first_boot_gate.finish(self.finished(), self.path)
        self.assertFalse(first_boot_gate.needs_setup(self.path))

    def test_a_start_that_stopped_half_way_is_still_asked(self):
        setup = first_boot.Setup({})
        setup.answer("language", "ar")
        result = first_boot_gate.finish(setup, self.path)
        self.assertFalse(result["complete"])
        self.assertIn("region", result["missing"])
        self.assertTrue(first_boot_gate.needs_setup(self.path))

    def test_the_next_start_keeps_the_answers_already_given(self):
        setup = first_boot.Setup({})
        setup.answer("language", "ar")
        first_boot_gate.finish(setup, self.path)
        again = first_boot_gate.start(self.path)
        self.assertEqual(again.answers["language"], "ar")
        self.assertEqual(again.missing()[0], "region")


class Window(Base):
    @unittest.skipUnless(HAVE_QT, NEEDS_QT)
    def test_the_window_is_the_questions_in_a_column(self):
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])   # a widget needs the app
        import first_boot_ui
        column = first_boot_gate.window_for(first_boot.Setup({}), language="ar")
        self.assertEqual(column.page.maximumWidth(), first_boot_ui.MAX_COLUMN_WIDTH)
        self.assertIsInstance(column.page, first_boot_ui.FirstBootPage)


if __name__ == "__main__":
    unittest.main()
