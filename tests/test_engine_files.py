"""A file's kind and size are free; its contents need a yes for that exact file."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import engine_files


class KindTests(unittest.TestCase):
    def test_a_text_file_is_text(self):
        self.assertEqual(engine_files.kind_of("notes.txt"), "text")

    def test_a_python_file_is_code(self):
        self.assertEqual(engine_files.kind_of("app.py"), "code")

    def test_a_json_file_is_data(self):
        self.assertEqual(engine_files.kind_of("config.json"), "data")

    def test_a_pdf_is_not_a_kind_the_engine_reads(self):
        self.assertEqual(engine_files.kind_of("report.pdf"), "")

    def test_a_name_without_a_dot_is_not_a_kind(self):
        self.assertEqual(engine_files.kind_of("README"), "")

    def test_the_kind_is_read_without_care_for_case(self):
        self.assertEqual(engine_files.kind_of("NOTES.TXT"), "text")

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            engine_files.kind_of("  ")


class InspectTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()

    def write(self, name, text):
        path = os.path.join(self.folder, name)
        Path(path).write_text(text, encoding="utf-8")
        return path

    def test_inspect_carries_no_contents(self):
        path = self.write("notes.txt", "سر مش عايزه يطلع")
        facts = engine_files.inspect(path)
        self.assertNotIn("سر", str(facts))

    def test_inspect_reports_the_size(self):
        path = self.write("notes.txt", "أربعة")
        self.assertGreater(engine_files.inspect(path)["bytes"], 0)

    def test_a_missing_file_says_it_is_missing(self):
        facts = engine_files.inspect(os.path.join(self.folder, "nothing.txt"))
        self.assertFalse(facts["exists"])

    def test_a_pdf_cannot_be_read(self):
        path = self.write("report.pdf", "not really a pdf")
        facts = engine_files.inspect(path)
        self.assertFalse(facts["can_read"])

    def test_the_unsupported_reason_is_in_arabic(self):
        path = self.write("photo.png", "x")
        self.assertIn("مابيقراهش", engine_files.inspect(path)["reason"])

    def test_a_file_over_the_limit_cannot_be_read(self):
        path = os.path.join(self.folder, "big.txt")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("ا" * 10)
        original = engine_files.MAX_BYTES
        engine_files.MAX_BYTES = 5
        try:
            self.assertFalse(engine_files.inspect(path)["can_read"])
        finally:
            engine_files.MAX_BYTES = original


class ConsentTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "notes.txt")
        Path(self.path).write_text("الجو حلو النهارده", encoding="utf-8")

    def test_without_a_yes_nothing_is_read(self):
        answer = engine_files.read(self.path)
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "no_consent")

    def test_the_refusal_says_a_yes_is_needed(self):
        self.assertIn("موافقتك", engine_files.read(self.path)["message"])

    def test_the_refusal_carries_no_text(self):
        self.assertEqual(engine_files.read(self.path)["text"], "")

    def test_with_a_yes_the_text_comes_back(self):
        answer = engine_files.read(self.path, consent=True)
        self.assertTrue(answer["ok"])
        self.assertIn("الجو", answer["text"])

    def test_a_missing_file_is_not_read_even_with_a_yes(self):
        answer = engine_files.read(os.path.join(self.folder, "nothing.txt"), consent=True)
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "missing")

    def test_a_pdf_is_not_read_even_with_a_yes(self):
        path = os.path.join(self.folder, "a.pdf")
        Path(path).write_text("x", encoding="utf-8")
        self.assertEqual(engine_files.read(path, consent=True)["reason"], "unsupported")


class MessageTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "notes.txt")
        Path(self.path).write_text("الجو حلو النهارده", encoding="utf-8")

    def test_the_message_carries_the_name_and_the_text(self):
        packed = engine_files.as_message(self.path, consent=True, question="لخصه")
        self.assertIn("notes.txt", packed["text"])
        self.assertIn("الجو", packed["text"])

    def test_the_question_is_at_the_end(self):
        packed = engine_files.as_message(self.path, consent=True, question="لخصه")
        self.assertTrue(packed["text"].rstrip().endswith("لخصه"))

    def test_no_message_without_a_yes(self):
        self.assertFalse(engine_files.as_message(self.path)["ok"])

    def test_a_long_file_is_cut_and_says_so(self):
        original = engine_files.MAX_CHARS
        engine_files.MAX_CHARS = 5
        try:
            packed = engine_files.as_message(self.path, consent=True)
            self.assertTrue(packed["truncated"])
            self.assertIn("أول", packed["text"])
        finally:
            engine_files.MAX_CHARS = original


class KindsTests(unittest.TestCase):
    def test_the_panel_can_say_what_is_accepted(self):
        listed = engine_files.kinds()
        self.assertIn(".txt", listed["text"])
        self.assertIn(".py", listed["code"])
        self.assertGreater(listed["limit_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
