"""A file becomes one readable message, or it is refused with a reason."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import chat_attachment


def reader(text="hello"):
    def read(name):
        return text
    return read


class ReadableTests(unittest.TestCase):
    def test_a_text_file_is_prepared(self):
        report = chat_attachment.prepare("notes.md", 100, reader("مرحبا"))
        self.assertTrue(report["ok"])

    def test_the_message_carries_the_file_name(self):
        report = chat_attachment.prepare("notes.md", 100, reader("مرحبا"))
        self.assertIn("notes.md", report["message"]["content"])

    def test_the_message_is_a_user_message(self):
        report = chat_attachment.prepare("notes.md", 100, reader("مرحبا"))
        self.assertEqual(report["message"]["role"], "user")

    def test_the_report_counts_the_characters(self):
        report = chat_attachment.prepare("a.txt", 5, reader("12345"))
        self.assertEqual(report["characters"], 5)

    def test_a_short_file_is_not_truncated(self):
        self.assertFalse(chat_attachment.prepare("a.txt", 5, reader("12345"))["truncated"])

    def test_a_long_file_is_truncated(self):
        report = chat_attachment.prepare("a.txt", 5, reader("x" * 100), max_chars=10)
        self.assertTrue(report["truncated"])

    def test_the_cut_says_how_much_was_left_out(self):
        report = chat_attachment.prepare("a.txt", 5, reader("x" * 100), max_chars=10)
        self.assertIn("90", report["message"]["content"])

    def test_the_cut_keeps_the_beginning(self):
        report = chat_attachment.prepare("a.txt", 5, reader("START" + "x" * 100), max_chars=10)
        self.assertIn("START", report["message"]["content"])

    def test_an_uppercase_extension_is_read(self):
        self.assertTrue(chat_attachment.prepare("NOTES.MD", 5, reader("hi"))["ok"])

    def test_every_listed_type_is_readable(self):
        for suffix in chat_attachment.READABLE:
            self.assertTrue(chat_attachment.prepare("file" + suffix, 5, reader("hi"))["ok"], suffix)


class RefusalTests(unittest.TestCase):
    def test_a_program_is_refused(self):
        self.assertFalse(chat_attachment.prepare("setup.exe", 5, reader("hi"))["ok"])

    def test_a_program_says_why(self):
        report = chat_attachment.prepare("setup.exe", 5, reader("hi"))
        self.assertEqual(report["reason"], chat_attachment.NOT_READABLE)

    def test_a_file_with_no_extension_is_refused(self):
        self.assertFalse(chat_attachment.prepare("passwd", 5, reader("hi"))["ok"])

    def test_a_file_over_the_limit_is_refused(self):
        report = chat_attachment.prepare("a.txt", chat_attachment.MAX_BYTES + 1, reader("hi"))
        self.assertEqual(report["reason"], chat_attachment.TOO_BIG)

    def test_an_oversized_file_is_never_read(self):
        calls = []

        def read(name):
            calls.append(name)
            return "hi"

        chat_attachment.prepare("a.txt", chat_attachment.MAX_BYTES + 1, read)
        self.assertEqual(calls, [])

    def test_an_empty_file_is_refused(self):
        self.assertEqual(chat_attachment.prepare("a.txt", 0, reader("   "))["reason"], chat_attachment.EMPTY)

    def test_a_file_with_no_name_is_refused(self):
        self.assertEqual(chat_attachment.prepare("  ", 5, reader("hi"))["reason"], chat_attachment.NO_NAME)

    def test_a_reader_that_fails_is_reported(self):
        def read(name):
            raise OSError("no such file")
        report = chat_attachment.prepare("a.txt", 5, read)
        self.assertFalse(report["ok"])
        self.assertIn("no such file", report["reason"])

    def test_a_reader_that_returns_something_else_is_reported(self):
        report = chat_attachment.prepare("a.txt", 5, lambda name: b"bytes")
        self.assertFalse(report["ok"])


class ShapeTests(unittest.TestCase):
    def test_a_size_must_be_a_whole_number(self):
        with self.assertRaises(ValueError):
            chat_attachment.prepare("a.txt", -1, reader())

    def test_a_reader_is_needed(self):
        with self.assertRaises(ValueError):
            chat_attachment.prepare("a.txt", 5, None)

    def test_the_size_limit_must_be_positive(self):
        with self.assertRaises(ValueError):
            chat_attachment.prepare("a.txt", 5, reader(), max_bytes=0)

    def test_the_character_limit_must_be_positive(self):
        with self.assertRaises(ValueError):
            chat_attachment.prepare("a.txt", 5, reader(), max_chars=0)


if __name__ == "__main__":
    unittest.main()
