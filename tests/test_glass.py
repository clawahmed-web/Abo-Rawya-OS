"""The see-through layer: alphas in one place, and a window that really is clear."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import app_chrome as chrome  # noqa: E402
from themes import AURORA  # noqa: E402

SURFACES = ("backdrop", "title_bar", "card", "card_border", "bar", "pill",
            "hover_card", "palette", "scrim")


class GlassTableTests(unittest.TestCase):
    def test_every_surface_is_see_through_but_not_invisible(self):
        for name in SURFACES:
            with self.subTest(surface=name):
                red, green, blue, alpha = chrome.glass_color(name)
                for value in (red, green, blue):
                    self.assertTrue(0 <= value <= 255)
                self.assertGreater(alpha, 0)
                self.assertLess(alpha, 255)

    def test_an_unknown_surface_is_refused(self):
        with self.assertRaises(ValueError):
            chrome.glass_color("plastic")

    def test_the_alpha_can_be_replaced_and_is_checked(self):
        self.assertEqual(chrome.glass_color("card", 90)[3], 90)
        for bad in (256, -1, True, "90"):
            with self.subTest(alpha=bad):
                with self.assertRaises(ValueError):
                    chrome.glass_color("card", bad)

    def test_the_card_stays_dark_so_white_text_survives_a_light_wallpaper(self):
        red, green, blue, _alpha = chrome.glass_color("card")
        self.assertLess(max(red, green, blue), 90)

    def test_css_color(self):
        self.assertEqual(chrome.css_color((16, 24, 44, 150)), "rgba(16,24,44,150)")
        for bad in ((16, 24, 44), (16, 24, 44, 300), ("16", 24, 44, 150)):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    chrome.css_color(bad)

    def test_hex_rgba_reads_a_theme_colour(self):
        self.assertEqual(chrome.hex_rgba("#5147ab", 200), (81, 71, 171, 200))
        for bad in ("5147ab", "#5147a", "#zzzzzz"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    chrome.hex_rgba(bad)

    def test_task_bar_height_stays_a_strip(self):
        self.assertGreaterEqual(chrome.task_bar_height(400), 40)
        self.assertLessEqual(chrome.task_bar_height(4000), 56)
        self.assertLessEqual(chrome.task_bar_height(400), chrome.task_bar_height(900))
        for bad in (0, -5, 40.5, True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    chrome.task_bar_height(bad)

    def test_the_sheet_takes_its_fills_from_the_table(self):
        sheet = chrome.glass_qss(AURORA)
        self.assertIn("#Card{background:" + chrome.css_color(chrome.glass_color("card")), sheet)
        self.assertIn("#HoverCard{background:" + chrome.css_color(chrome.glass_color("hover_card")), sheet)
        self.assertIn("#Palette{background:" + chrome.css_color(chrome.glass_color("palette")), sheet)
        self.assertIn("#TitleBar{background:" + chrome.css_color(chrome.glass_color("title_bar")), sheet)
        self.assertIn(chrome.css_color(chrome.hex_rgba(AURORA.accent, 200)), sheet)

    def test_labels_paint_no_box_on_a_glass_surface(self):
        self.assertIn("QLabel{background:transparent;}", chrome.glass_qss(AURORA))

    def test_the_sheet_needs_a_theme(self):
        for bad in (None, "aurora", object()):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    chrome.glass_qss(bad)

class FrameTests(unittest.TestCase):
    """The window's own frame is part of the look, not the desktop's default."""

    def test_the_title_bar_is_our_dark_strip_with_the_accent_under_it(self):
        sheet = chrome.glass_qss(AURORA)
        self.assertIn("#TitleBar{background:" + chrome.css_color(chrome.glass_color("title_bar")), sheet)
        self.assertIn("border-bottom:1px solid", sheet)

    def test_the_window_buttons_are_ours_and_answer_the_mouse(self):
        sheet = chrome.glass_qss(AURORA)
        self.assertIn("#WindowButton{background:transparent;border:0;}", sheet)
        self.assertIn("#WindowButton:hover", sheet)

    def test_a_scrollbar_is_a_thin_handle_on_no_track(self):
        sheet = chrome.glass_qss(AURORA)
        self.assertIn("QScrollBar:vertical{background:transparent;", sheet)
        self.assertIn("QScrollBar::handle:vertical{", sheet)
        # No arrows: an arrow button on a scrollbar is the desktop's own look.
        self.assertIn("QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0;}", sheet)

    def test_the_scrollbar_handle_reacts_to_the_mouse(self):
        sheet = chrome.glass_qss(AURORA)
        self.assertIn("QScrollBar::handle:vertical:hover", sheet)



try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import app_chrome_ui as chrome_ui  # noqa: E402
import command_palette as palette  # noqa: E402
import command_palette_ui as palette_ui  # noqa: E402
import hub_shell  # noqa: E402

app = QApplication.instance() or QApplication([])


class GlassWindowTests(unittest.TestCase):
    def test_the_window_is_really_translucent(self):
        window = chrome_ui.ChromeWindow("أبو راوي", "مركز البرامج")
        try:
            self.assertTrue(window.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
            self.assertTrue(window.testAttribute(Qt.WidgetAttribute.WA_StyledBackground)
                            or window.backdrop is not None)
        finally:
            window.deleteLater()

    def test_the_window_paints_no_opaque_fill(self):
        window = chrome_ui.ChromeWindow("أبو راوي", "مركز البرامج")
        window.resize(400, 300)
        window.show()
        app.processEvents()
        image = QImage(window.width(), window.height(),
                       QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        window.render(image)
        window.deleteLater()
        alphas = {image.pixelColor(x, y).alpha()
                  for y in range(40, window.height() - 40, 17)
                  for x in range(20, window.width() - 20, 17)}
        self.assertTrue(any(alpha < 255 for alpha in alphas), "nothing shows through")
        self.assertGreater(max(alphas), 0, "the window painted nothing at all")

    def test_the_window_has_no_full_width_strip(self):
        # The strip was a placeholder; the bar floats over the window instead.
        window = chrome_ui.ChromeWindow("أبو راوي", "مركز البرامج")
        try:
            self.assertFalse(hasattr(window, "task_bar"))
        finally:
            window.deleteLater()

    def test_the_shell_brings_the_glass_sheet_with_it(self):
        window = hub_shell.Shell()
        try:
            sheet = window.styleSheet()
            self.assertIn("#Card{", sheet)
            self.assertIn("#HoverCard{", sheet)
        finally:
            window.deleteLater()

    def test_the_palette_is_named_for_the_glass_rules(self):
        dialog = palette_ui.PaletteDialog([palette.Entry("cmd:refresh", "تحديث", ("refresh",))])
        try:
            self.assertEqual(dialog.objectName(), "Palette")
        finally:
            dialog.deleteLater()

    def test_blur_behind_reports_what_it_got(self):
        window = chrome_ui.ChromeWindow("أبو راوي", "مركز البرامج")
        try:
            self.assertIn(chrome_ui.enable_blur_behind(window), (True, False))
        finally:
            window.deleteLater()
        with self.assertRaises(ValueError):
            chrome_ui.enable_blur_behind(None)


if __name__ == "__main__":
    unittest.main()
