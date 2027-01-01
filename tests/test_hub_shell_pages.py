"""The hardware page inside the shell: opening it, leaving it, and what it holds."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QPushButton
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hub_shell  # noqa: E402
import hardware_panel_ui  # noqa: E402

app = QApplication.instance() or QApplication([])


class PageTests(unittest.TestCase):
    def shell(self):
        window = hub_shell.Shell()
        window.resize(900, 640)
        return window

    def test_the_palette_offers_the_hardware_page(self):
        ids = [entry.id for entry in hub_shell.entries()]
        self.assertIn("page:hardware", ids)

    def test_choosing_the_page_shows_the_hardware_panel(self):
        window = self.shell()
        try:
            window.choose("page:hardware")
            self.assertEqual(window.page, "hardware")
            self.assertIsInstance(window.panel.panel, hardware_panel_ui.HardwarePanel)
        finally:
            window.deleteLater()

    def test_leaving_the_page_puts_the_cards_back(self):
        window = self.shell()
        try:
            window.choose("page:hardware")
            window.show_cards()
            self.assertIsNone(window.page)
            self.assertFalse(isinstance(getattr(window.panel, "panel", None),
                                        hardware_panel_ui.HardwarePanel))
        finally:
            window.deleteLater()

    def test_a_refresh_on_the_hardware_page_reads_the_machine_again(self):
        window = self.shell()
        try:
            window.choose("page:hardware")
            window.refresh()
            self.assertEqual(window.page, "hardware")
            self.assertIsInstance(window.panel.panel, hardware_panel_ui.HardwarePanel)
        finally:
            window.deleteLater()

    def test_the_palette_offers_the_programs_page(self):
        ids = [entry.id for entry in hub_shell.entries()]
        self.assertIn("page:programs", ids)

    def test_choosing_the_programs_page_shows_it_and_no_button(self):
        window = self.shell()
        try:
            window.choose("page:programs")
            self.assertEqual(window.page, "programs")
            self.assertEqual(window.panel.findChildren(QPushButton), [])
        finally:
            window.deleteLater()

    def test_the_programs_page_is_left_the_same_way_the_hardware_page_is(self):
        window = self.shell()
        try:
            window.choose("page:programs")
            window.show_cards()
            self.assertIsNone(window.page)
        finally:
            window.deleteLater()

    def test_the_page_offers_no_button_that_could_change_a_driver(self):
        window = self.shell()
        try:
            window.choose("page:hardware")
            self.assertEqual(window.panel.panel.findChildren(QPushButton), [])
        finally:
            window.deleteLater()

    def test_the_page_scrolls_when_the_machine_has_more_devices_than_the_window(self):
        window = self.shell()
        try:
            page = window.show_hardware()
            self.assertTrue(hasattr(page, "setWidgetResizable"))
            self.assertTrue(page.widgetResizable())
        finally:
            window.deleteLater()


if __name__ == "__main__":
    unittest.main()
