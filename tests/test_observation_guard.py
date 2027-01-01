"""The mascot notices geometry and state, and never anything that carries content."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import observation_guard as guard  # noqa: E402


class AllowedKindTests(unittest.TestCase):
    def test_a_cursor_position_is_allowed(self):
        self.assertTrue(guard.allowed(guard.CURSOR))

    def test_a_window_rectangle_is_allowed(self):
        self.assertTrue(guard.allowed(guard.WINDOW))

    def test_media_state_is_allowed(self):
        self.assertTrue(guard.allowed(guard.MEDIA))

    def test_idle_time_is_allowed(self):
        self.assertTrue(guard.allowed(guard.IDLE))

    def test_an_unknown_kind_is_not_allowed(self):
        self.assertFalse(guard.allowed("everything"))


class RefusedKindTests(unittest.TestCase):
    def test_a_screenshot_is_refused(self):
        self.assertFalse(guard.check("screenshot")["allowed"])

    def test_a_window_title_is_refused(self):
        self.assertFalse(guard.check("window_title")["allowed"])

    def test_the_clipboard_is_refused(self):
        self.assertFalse(guard.check("clipboard")["allowed"])

    def test_typed_text_is_refused(self):
        self.assertFalse(guard.check("typed_text")["allowed"])

    def test_file_contents_are_refused(self):
        self.assertFalse(guard.check("file_contents")["allowed"])

    def test_audio_is_refused(self):
        self.assertFalse(guard.check("audio")["allowed"])

    def test_a_refused_kind_carries_no_fields(self):
        self.assertEqual(guard.check("screenshot", {"x": 1})["fields"], {})

    def test_a_refused_kind_says_why(self):
        self.assertIn("screenshot", guard.check("screenshot")["reason"])


class FieldTests(unittest.TestCase):
    def test_a_cursor_keeps_its_position(self):
        self.assertEqual(guard.sanitize(guard.CURSOR, {"x": 5, "y": 7}), {"x": 5, "y": 7})

    def test_a_window_keeps_its_rectangle(self):
        fields = guard.sanitize(guard.WINDOW, {"x": 0, "y": 0, "width": 800, "height": 600})
        self.assertEqual(fields["width"], 800)

    def test_a_cursor_with_text_is_refused(self):
        self.assertFalse(guard.check(guard.CURSOR, {"x": 1, "y": 2, "text": "secret"})["allowed"])

    def test_the_extra_field_is_named(self):
        self.assertIn("text", guard.check(guard.CURSOR, {"x": 1, "text": "s"})["reason"])

    def test_an_undeclared_field_is_dropped_from_the_clean_answer(self):
        self.assertEqual(guard.sanitize(guard.MEDIA, {"playing": True}), {"playing": True})

    def test_sanitize_refuses_a_refused_kind(self):
        with self.assertRaises(ValueError):
            guard.sanitize("clipboard", {})

    def test_a_kind_is_required(self):
        with self.assertRaises(ValueError):
            guard.check("  ")

    def test_fields_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            guard.check(guard.CURSOR, ["x", "y"])


class PolicyTests(unittest.TestCase):
    def test_every_allowed_kind_declares_its_fields(self):
        for kind in guard.ALLOWED:
            self.assertTrue(guard.ALLOWED[kind])

    def test_no_refused_kind_is_also_allowed(self):
        for kind in guard.REFUSED:
            self.assertNotIn(kind, guard.ALLOWED)

    def test_the_allowed_fields_carry_no_content_names(self):
        banned = ("text", "title", "content", "url", "clipboard")
        for kind, fields in guard.ALLOWED.items():
            for name in fields:
                self.assertNotIn(name, banned, kind)


class DescribeTests(unittest.TestCase):
    def test_an_allowed_answer_has_a_line(self):
        self.assertIn("cursor", guard.describe(guard.check(guard.CURSOR)))

    def test_a_description_needs_an_answer(self):
        with self.assertRaises(ValueError):
            guard.describe({})


if __name__ == "__main__":
    unittest.main()
