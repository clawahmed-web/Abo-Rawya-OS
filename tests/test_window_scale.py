"""A window gets the largest scale it can take, and never more."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QLabel
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import hidpi_fit  # noqa: E402
import window_measure  # noqa: E402
import window_scale  # noqa: E402

app = QApplication.instance() or QApplication([])
LINE = "الصيانة الذاتية: ٣ أعطال، ٢ أسباب معروفة، ١ مش معروف"


class Window:
    def __init__(self, text=LINE):
        self.widget = QLabel(text)
        self.widget.setWordWrap(False)

    def close(self):
        self.widget.close()


class ChooseTests(unittest.TestCase):
    def setUp(self):
        self.window = Window()
        self.addCleanup(self.window.close)

    def test_a_wide_screen_gets_the_biggest_scale(self):
        self.assertEqual(window_scale.choose(self.window.widget, (1920, 1080))["scale"], 200)

    def test_a_narrow_screen_gets_the_smallest_scale(self):
        self.assertEqual(window_scale.choose(self.window.widget, (360, 240))["scale"], 100)

    def test_the_answer_says_whether_it_fits(self):
        self.assertTrue(window_scale.choose(self.window.widget, (1920, 1080))["fits"])
        self.assertFalse(window_scale.choose(self.window.widget, (200, 120))["fits"])

    def test_a_bad_screen_is_refused(self):
        with self.assertRaises(ValueError):
            window_scale.choose(self.window.widget, (1920,))

    def test_the_chosen_scale_really_holds_the_window(self):
        chosen = window_scale.choose(self.window.widget, (1920, 1080))
        base = window_measure.measure(self.window.widget, hidpi_fit.SCALES[0])
        self.assertEqual(chosen["needed"], list(hidpi_fit.needed(base, chosen["scale"])))
        self.assertGreaterEqual(chosen["needed"][0], window_measure.measure(self.window.widget, chosen["scale"])[0])


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.window = Window()
        self.addCleanup(self.window.close)

    def test_the_font_grows_to_the_chosen_scale(self):
        before = self.window.widget.font().pixelSize()
        result = window_scale.apply(self.window.widget, (1920, 1080))
        self.assertEqual(result["scale"], 200)
        self.assertGreater(self.window.widget.font().pixelSize(), before)

    def test_the_font_keeps_the_original_size_as_its_base(self):
        base = window_scale.base_pixels(self.window.widget)
        window_scale.apply(self.window.widget, (1920, 1080))
        self.assertEqual(window_scale.base_pixels(self.window.widget), base)

    def test_switching_screens_twice_does_not_compound(self):
        window_scale.apply(self.window.widget, (1920, 1080))
        big = self.window.widget.font().pixelSize()
        window_scale.apply(self.window.widget, (1920, 1080))
        self.assertEqual(self.window.widget.font().pixelSize(), big)

    def test_a_narrow_screen_keeps_the_small_scale(self):
        result = window_scale.apply(self.window.widget, (360, 240))
        self.assertEqual(result["scale"], 100)

    def test_the_window_is_given_the_size_it_needs(self):
        result = window_scale.apply(self.window.widget, (1920, 1080))
        size = self.window.widget.minimumSize()
        self.assertEqual([size.width(), size.height()], list(result["needed"]))


class DescribeTests(unittest.TestCase):
    def setUp(self):
        self.window = Window()
        self.addCleanup(self.window.close)

    def test_a_fitting_window_says_its_scale(self):
        line = window_scale.describe(window_scale.apply(self.window.widget, (1920, 1080)))
        self.assertIn("٢٠٠", line)

    def test_a_window_that_never_fits_says_how_much_it_overflows(self):
        line = window_scale.describe(window_scale.apply(self.window.widget, (200, 120)))
        self.assertIn("زيادة", line)

    def test_describe_needs_an_answer(self):
        with self.assertRaises(ValueError):
            window_scale.describe({"fits": True})


if __name__ == "__main__":
    unittest.main()
