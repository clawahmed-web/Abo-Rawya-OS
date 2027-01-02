import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from app_chrome import bar_height, clock_text, cover_fit, drag_offset, title_for

try:
    import PyQt6.QtWidgets  # noqa: F401
    HAVE_QT = True
except ImportError:
    HAVE_QT = False
NEEDS_QT = "PyQt6 is not installed on this runner"
# A QApplication that outlives every test in this module: a widget built after its
# application was collected aborts the interpreter.
APPLICATION = None


class Title(unittest.TestCase):
    def test_app_and_page(self):
        self.assertEqual(title_for("أبو راوي", "الإعدادات"), "أبو راوي — الإعدادات")

    def test_app_alone(self):
        self.assertEqual(title_for("  أبو راوي  "), "أبو راوي")

    def test_empty_page_adds_no_separator(self):
        self.assertEqual(title_for("أبو راوي", "   "), "أبو راوي")

    def test_a_nameless_app_is_refused(self):
        with self.assertRaises(ValueError):
            title_for("   ")


class Bar(unittest.TestCase):
    def test_bar_follows_a_tall_window(self):
        self.assertEqual(bar_height(1200), 72)

    def test_bar_stays_usable_in_a_short_window(self):
        self.assertEqual(bar_height(300), 40)

    def test_bad_height_is_refused(self):
        with self.assertRaises(ValueError):
            bar_height(0)


class Drag(unittest.TestCase):
    def test_offset_is_the_difference(self):
        self.assertEqual(drag_offset((100, 50), (130, 40)), (30, -10))

    def test_a_point_must_be_a_pair(self):
        with self.assertRaises(ValueError):
            drag_offset((1, 2, 3), (1, 2))

    def test_numbers_only(self):
        with self.assertRaises(ValueError):
            drag_offset(("a", 2), (1, 2))


class Cover(unittest.TestCase):
    def test_wide_window_scales_to_width(self):
        fit = cover_fit((1920, 1080), (2560, 1080))
        self.assertEqual(fit["size"], (2560, 1440))
        self.assertEqual(fit["offset"], (0, -180))

    def test_tall_window_scales_to_height(self):
        fit = cover_fit((1920, 1080), (1280, 1600))
        self.assertEqual(fit["size"], (2844, 1600))
        self.assertLess(fit["offset"][0], 0)

    def test_same_size_needs_no_scaling(self):
        fit = cover_fit((800, 600), (800, 600))
        self.assertEqual(fit["scale"], 1.0)
        self.assertEqual(fit["offset"], (0, 0))

    def test_never_stretches_past_the_window(self):
        fit = cover_fit((4000, 3000), (1000, 700))
        self.assertGreaterEqual(fit["size"][0], 1000)
        self.assertGreaterEqual(fit["size"][1], 700)

    def test_zero_size_is_refused(self):
        with self.assertRaises(ValueError):
            cover_fit((0, 100), (100, 100))


class Clock(unittest.TestCase):
    def _moment(self, hour, minute):
        import datetime
        return datetime.datetime(2027, 1, 1, hour, minute)

    def test_the_clock_follows_the_language(self):
        # English by default: Latin digits with AM/PM. Arabic is a choice and keeps
        # the Arabic-Indic digits and ص/م.
        self.assertEqual(clock_text(self._moment(9, 5)), "9:05 AM")
        self.assertEqual(clock_text(self._moment(15, 40)), "3:40 PM")
        self.assertEqual(clock_text(self._moment(0, 0)), "12:00 AM")
        self.assertEqual(clock_text(self._moment(9, 5), arabic=True), "٩:٠٥ ص")
        self.assertEqual(clock_text(self._moment(15, 40), arabic=True), "٣:٤٠ م")

    @unittest.skipUnless(HAVE_QT, NEEDS_QT)
    def test_the_title_bar_clock_asks_the_language_instead_of_forcing_latin(self):
        import datetime
        import localization
        from PyQt6.QtWidgets import QApplication
        from app_chrome_ui import TitleBar
        # Kept in a name: an application nobody holds is collected and the next
        # widget creation aborts the interpreter.
        application = QApplication.instance() or QApplication([])
        self.assertIsNotNone(application)
        # The bar reads the clock when it ticks, so the test has to hand it a
        # moment: reading the runner's own clock made this pass before noon and
        # fail after it, which measured the runner and not the window.
        text = self.clock_at(TitleBar, datetime.datetime(2026, 1, 2, 9, 5), "ar")
        self.assertTrue(text.endswith("ص"))
        self.assertTrue(text[0] in "٠١٢٣٤٥٦٧٨٩")

    def clock_at(self, title_bar, moment, language):
        """The title bar's clock at a fixed moment, in the language given."""
        import types
        global APPLICATION
        from PyQt6.QtWidgets import QApplication
        APPLICATION = QApplication.instance() or QApplication([])
        import app_chrome_ui
        import localization
        real_language = localization.load_language
        real_datetime = app_chrome_ui.datetime
        localization.load_language = lambda: language
        app_chrome_ui.datetime = types.SimpleNamespace(datetime=types.SimpleNamespace(now=lambda: moment))
        try:
            bar = title_bar("أبو راوي", "البرامج")
            bar.tick()
            return bar.clock.text()
        finally:
            app_chrome_ui.datetime = real_datetime
            localization.load_language = real_language

    @unittest.skipUnless(HAVE_QT, NEEDS_QT)
    def test_the_same_clock_after_noon_says_so(self):
        import datetime
        from app_chrome_ui import TitleBar
        text = self.clock_at(TitleBar, datetime.datetime(2026, 1, 2, 13, 5), "ar")
        self.assertTrue(text.endswith("م"))
        self.assertTrue(text[0] in "٠١٢٣٤٥٦٧٨٩")

    @unittest.skipUnless(HAVE_QT, NEEDS_QT)
    def test_an_english_window_keeps_latin_digits(self):
        import datetime
        from app_chrome_ui import TitleBar
        self.assertEqual(self.clock_at(TitleBar, datetime.datetime(2026, 1, 2, 13, 5), "en"), "1:05 PM")

    def test_a_clock_needs_a_time(self):
        with self.assertRaises(ValueError):
            clock_text("15:40")
