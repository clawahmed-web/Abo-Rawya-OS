"""A boot screenshot counts as a desktop only when a desktop is drawn in it.

The frame that was published showed the first-start window on a black screen:
the readiness marker says plasmashell exists, not that the wallpaper, the panel
and the mascot are on screen. These tests feed the reader synthetic frames - a
window on black, a painted desktop, a monochrome screen - so the judgement is
checked against pictures whose answer is known, without a guest to boot.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from live_desktop_capture import judge, screenshot_report  # noqa: E402

WIDTH, HEIGHT = 640, 480


def _ppm(rows):
    return b"P6\n%d %d\n255\n" % (WIDTH, HEIGHT) + b"".join(rows)


def _gradient(x, y, base=40):
    """A colour that differs across the frame, so a picture has real colour in it."""
    return bytes(((base + x % 180) % 256, (base + y % 160) % 256, (base + (x + y) % 140) % 256))


def window_on_black():
    """A lit window in the middle of a black screen: the frame that was published."""
    rows = []
    for y in range(HEIGHT):
        row = bytearray()
        for x in range(WIDTH):
            inside = 80 <= x < WIDTH - 80 and 20 <= y < HEIGHT - 20
            row += _gradient(x, y) if inside else b"\x00\x00\x00"
        rows.append(bytes(row))
    return _ppm(rows)


def painted_desktop():
    """A wallpaper to every edge, with a panel along the bottom."""
    rows = []
    for y in range(HEIGHT):
        row = bytearray()
        for x in range(WIDTH):
            if y >= HEIGHT - 30:
                row += bytes((32, 36, 52))          # the panel
            else:
                row += _gradient(x, y)
        rows.append(bytes(row))
    return _ppm(rows)


def monochrome():
    return _ppm([b"\xff\xff\xff" * WIDTH] * HEIGHT)


class TheFrameSaysWhatIsInIt(unittest.TestCase):
    def _report(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frame.ppm"
            path.write_bytes(data)
            return screenshot_report(path)

    def test_a_window_on_a_black_screen_is_not_a_desktop(self):
        report = self._report(window_on_black())
        self.assertLess(report["edge_lit_fraction"], 0.90)
        reasons = judge(report)
        self.assertTrue(reasons)
        self.assertIn("edges are black", reasons[0])

    def test_a_painted_desktop_passes(self):
        report = self._report(painted_desktop())
        self.assertGreaterEqual(report["edge_lit_fraction"], 0.90)
        self.assertGreaterEqual(report["colour_count"], 64)
        self.assertEqual(judge(report), [])

    def test_a_flat_screen_is_refused_before_it_is_judged(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frame.ppm"
            path.write_bytes(monochrome())
            with self.assertRaises(ValueError):
                screenshot_report(path)

    def test_a_frame_too_small_to_be_a_desktop_is_refused(self):
        small = b"P6\n320 240\n255\n" + bytes(320 * 240 * 3)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frame.ppm"
            path.write_bytes(small)
            with self.assertRaises(ValueError):
                screenshot_report(path)


class TheJudgementNamesWhatIsMissing(unittest.TestCase):
    def test_each_reason_is_the_one_that_applies(self):
        reasons = judge({"edge_lit_fraction": 0.2, "colour_count": 200,
                         "visible_fraction": 0.9})
        self.assertEqual(len(reasons), 1)
        self.assertIn("edges are black", reasons[0])
        reasons = judge({"edge_lit_fraction": 1.0, "colour_count": 8,
                         "visible_fraction": 0.9})
        self.assertEqual(len(reasons), 1)
        self.assertIn("too few", reasons[0])
        reasons = judge({"edge_lit_fraction": 1.0, "colour_count": 200,
                         "visible_fraction": 0.05})
        self.assertEqual(len(reasons), 1)
        self.assertIn("lit", reasons[0])

    def test_a_frame_with_nothing_wrong_has_no_reasons(self):
        self.assertEqual(judge({"edge_lit_fraction": 1.0, "colour_count": 200,
                                "visible_fraction": 0.9}), [])


if __name__ == "__main__":
    unittest.main()
