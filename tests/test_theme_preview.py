"""A template drawn as the page it would become, from the catalogue's own colours."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtGui import QColor
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import theme_catalog  # noqa: E402
import theme_preview  # noqa: E402

app = QApplication.instance() or QApplication([])
ENTRY = theme_catalog.catalogue()[0]


def entry_with(**changes):
    for candidate in theme_catalog.catalogue():
        if all(candidate[key] == value for key, value in changes.items()):
            return candidate
    raise AssertionError("no template with " + str(changes))


class PlanTests(unittest.TestCase):
    def test_the_plan_uses_the_catalogue_entry(self):
        data = theme_preview.plan(ENTRY["id"])
        self.assertEqual(data["entry"]["colors"], ENTRY["colors"])
        self.assertEqual(data["size"], theme_preview.PAGE)

    def test_a_sharp_template_has_square_blocks(self):
        sharp = entry_with(radius="sharp")
        self.assertEqual(theme_preview.plan(sharp["id"])["corner"], 0)

    def test_a_round_template_has_round_blocks(self):
        self.assertGreater(theme_preview.plan(entry_with(radius="round")["id"])["corner"], 0)

    def test_a_roomy_template_has_more_blocks_than_a_compact_one(self):
        compact = theme_preview.plan(entry_with(density="compact")["id"])
        roomy = theme_preview.plan(entry_with(density="roomy")["id"])
        self.assertLess(len(compact["blocks"]), len(roomy["blocks"]))

    def test_the_blocks_sit_inside_the_page(self):
        data = theme_preview.plan(ENTRY["id"], (420, 300))
        for block in data["blocks"]:
            self.assertGreaterEqual(block.left(), 0)
            self.assertLessEqual(block.right(), 420)

    def test_an_unknown_template_is_refused(self):
        with self.assertRaises(ValueError):
            theme_preview.plan("no-such-template")

    def test_a_template_id_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            theme_preview.plan(12)

    def test_a_size_of_zero_is_refused(self):
        with self.assertRaises(ValueError):
            theme_preview.plan(ENTRY["id"], (0, 300))


class DrawTests(unittest.TestCase):
    def setUp(self):
        self.widget = theme_preview.ThemePreview(ENTRY["id"])
        self.addCleanup(self.widget.close)

    def test_the_page_is_the_size_asked_for(self):
        self.assertEqual((self.widget.width(), self.widget.height()), theme_preview.PAGE)

    def test_the_page_is_named_for_a_screen_reader(self):
        self.assertIn(ENTRY["name"], self.widget.accessibleName())

    def test_the_background_comes_from_the_template(self):
        image = self.widget.grab().toImage()
        corner = image.pixelColor(self.widget.width() - 2, self.widget.height() - 2)
        self.assertEqual(corner, QColor(ENTRY["colors"]["background"]))

    def test_the_accent_bar_comes_from_the_template(self):
        image = self.widget.grab().toImage()
        bar = image.pixelColor(self.widget.width() // 2, 2)
        self.assertEqual(bar, QColor(ENTRY["colors"]["accent"]))

    def test_the_title_is_drawn_in_the_template_text_colour(self):
        image = self.widget.grab().toImage()
        data = self.widget.data
        y = int(data["title"].center().y())
        row = [image.pixelColor(x, y) for x in range(self.widget.width())]
        self.assertIn(QColor(ENTRY["colors"]["text"]), row)

    def test_the_picture_is_not_blank(self):
        image = self.widget.grab().toImage()
        colours = {image.pixelColor(x, y).name() for x in range(0, self.widget.width(), 12)
                   for y in range(0, self.widget.height(), 12)}
        self.assertGreaterEqual(len(colours), 2)

    def test_render_gives_back_a_picture(self):
        picture = theme_preview.render(ENTRY["id"])
        self.assertEqual((picture.width(), picture.height()), theme_preview.PAGE)

    def test_an_unknown_template_is_refused_when_drawing_too(self):
        with self.assertRaises(ValueError):
            theme_preview.ThemePreview("no-such-template")


if __name__ == "__main__":
    unittest.main()
