"""Arabic windows must be right to left, and paths and versions must not be flipped.

The module needs PyQt6, so the whole file is skipped on a runner that does not
have it, and runs in full where it does.
"""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication, QLabel, QTabWidget, QVBoxLayout, QWidget

    from rtl_apply import apply_direction, describe, direction_for, keeps_left_to_right
    HAVE_QT = True
except Exception:
    HAVE_QT = False

NEEDS_QT = "PyQt6 is not installed on this runner"


@unittest.skipUnless(HAVE_QT, NEEDS_QT)
class DirectionTests(unittest.TestCase):
    def test_arabic_is_right_to_left(self):
        self.assertEqual(direction_for("ar"), Qt.LayoutDirection.RightToLeft)

    def test_english_is_left_to_right(self):
        self.assertEqual(direction_for("en"), Qt.LayoutDirection.LeftToRight)

    def test_language_names_are_case_insensitive(self):
        self.assertEqual(direction_for(" AR "), Qt.LayoutDirection.RightToLeft)

    def test_an_unknown_language_falls_back_to_left_to_right(self):
        self.assertEqual(direction_for("xx"), Qt.LayoutDirection.LeftToRight)

    def test_a_non_string_is_refused(self):
        with self.assertRaises(ValueError):
            direction_for(None)


@unittest.skipUnless(HAVE_QT, NEEDS_QT)
class StringTests(unittest.TestCase):
    def test_an_absolute_path_keeps_its_order(self):
        self.assertTrue(keeps_left_to_right("/home/owner/Downloads"))

    def test_a_home_path_keeps_its_order(self):
        self.assertTrue(keeps_left_to_right("~/Documents"))

    def test_a_link_keeps_its_order(self):
        self.assertTrue(keeps_left_to_right("https://github.com/clawahmed-web"))

    def test_a_digest_keeps_its_order(self):
        self.assertTrue(keeps_left_to_right(
            "e881d42cdd7c13f6af83a5a93d3ca8c11c21272ed09d799ee19313bd1487e2c9"))

    def test_a_version_keeps_its_order(self):
        self.assertTrue(keeps_left_to_right("v1.2-iso-2026-12-27"))
        self.assertTrue(keeps_left_to_right("1.2.3"))

    def test_a_number_keeps_its_order(self):
        self.assertTrue(keeps_left_to_right("1,900,000,000"))
        self.assertTrue(keeps_left_to_right("42%"))

    def test_arabic_words_do_not_keep_their_order(self):
        self.assertFalse(keeps_left_to_right("مركز الأمان"))

    def test_english_words_do_not_keep_their_order(self):
        self.assertFalse(keeps_left_to_right("Security Center"))

    def test_empty_text_is_not_a_special_case(self):
        self.assertFalse(keeps_left_to_right("   "))

    def test_non_string_is_refused(self):
        with self.assertRaises(ValueError):
            keeps_left_to_right(12)


@unittest.skipUnless(HAVE_QT, NEEDS_QT)
class ApplyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def build(self):
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(QLabel("مركز الأمان"))
        tabs = QTabWidget()
        tabs.addTab(QLabel("الخدمات"), "الخدمات")
        tabs.addTab(QLabel("الجدار"), "الجدار")
        layout.addWidget(tabs)
        self.addCleanup(root.deleteLater)
        return root, tabs

    def test_arabic_reaches_the_root_and_every_child(self):
        root, tabs = self.build()
        result = apply_direction(root, "ar")
        self.assertEqual(result["direction"], "rtl")
        self.assertEqual(root.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(tabs.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertGreaterEqual(result["widgets"], 3)

    def test_english_returns_the_tree_to_left_to_right(self):
        root, tabs = self.build()
        apply_direction(root, "ar")
        result = apply_direction(root, "en")
        self.assertEqual(result["direction"], "ltr")
        self.assertEqual(tabs.layoutDirection(), Qt.LayoutDirection.LeftToRight)

    def test_applying_twice_is_harmless(self):
        root, _ = self.build()
        first = apply_direction(root, "ar")
        second = apply_direction(root, "ar")
        self.assertEqual(first["widgets"], second["widgets"])

    def test_no_widget_is_refused(self):
        with self.assertRaises(ValueError):
            apply_direction(None, "ar")


@unittest.skipUnless(HAVE_QT, NEEDS_QT)
class DescribeTests(unittest.TestCase):
    def test_rtl_sentence(self):
        self.assertIn("Right to left", describe({"direction": "rtl", "widgets": 4}))

    def test_ltr_sentence(self):
        self.assertIn("Left to right", describe({"direction": "ltr", "widgets": 1}))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"direction": "sideways"})


if __name__ == "__main__":
    unittest.main()
