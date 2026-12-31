"""A download is classified, and the dangerous kinds never open by themselves."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import download_gate as gate  # noqa: E402


class KindTests(unittest.TestCase):
    def test_the_extension_is_read_in_lower_case(self):
        self.assertEqual(gate.extension("Report.PDF"), "pdf")

    def test_a_name_without_an_extension_has_none(self):
        self.assertEqual(gate.extension("README"), "")

    def test_a_document_is_a_document(self):
        self.assertEqual(gate.kind_of("notes.txt"), "document")

    def test_an_image_is_an_image(self):
        self.assertEqual(gate.kind_of("photo.jpeg"), "image")

    def test_media_is_media(self):
        self.assertEqual(gate.kind_of("song.mp3"), "media")

    def test_an_archive_is_an_archive(self):
        self.assertEqual(gate.kind_of("backup.tar"), "archive")

    def test_an_installer_is_an_executable(self):
        self.assertEqual(gate.kind_of("setup.exe"), "executable")

    def test_a_script_is_a_script(self):
        self.assertEqual(gate.kind_of("run.sh"), "script")

    def test_something_unknown_stays_unknown(self):
        self.assertEqual(gate.kind_of("weird.xyzzy"), "other")

    def test_a_name_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            gate.kind_of(None)


class DecideTests(unittest.TestCase):
    def test_a_document_opens_by_the_owners_choice(self):
        answer = gate.decide("report.pdf")
        self.assertEqual(answer["action"], gate.OPEN)
        self.assertFalse(answer["needs_scan"])
        self.assertTrue(gate.opens_by_itself(answer))

    def test_an_executable_without_a_scan_goes_to_the_scanner(self):
        answer = gate.decide("setup.exe")
        self.assertEqual(answer["action"], gate.REVIEW)
        self.assertTrue(answer["needs_scan"])
        self.assertFalse(gate.opens_by_itself(answer))

    def test_an_executable_with_a_bad_verdict_is_refused(self):
        answer = gate.decide("setup.exe", "bad")
        self.assertEqual(answer["action"], gate.REFUSE)
        self.assertFalse(gate.opens_by_itself(answer))

    def test_an_executable_with_a_good_verdict_still_asks_the_owner(self):
        answer = gate.decide("setup.exe", "good")
        self.assertEqual(answer["action"], gate.ASK)
        self.assertFalse(gate.opens_by_itself(answer))

    def test_a_script_is_treated_like_an_executable(self):
        self.assertEqual(gate.decide("run.sh")["action"], gate.REVIEW)

    def test_an_archive_is_scanned_before_it_is_unpacked(self):
        self.assertEqual(gate.decide("backup.zip")["action"], gate.REVIEW)

    def test_an_unknown_kind_is_asked_about(self):
        answer = gate.decide("weird.xyzzy")
        self.assertEqual(answer["action"], gate.ASK)

    def test_a_verdict_that_is_neither_good_nor_bad_is_refused(self):
        with self.assertRaises(ValueError):
            gate.decide("setup.exe", "maybe")

    def test_the_verdict_is_read_case_insensitively(self):
        self.assertEqual(gate.decide("setup.exe", " GOOD ")["action"], gate.ASK)

    def test_the_answer_names_the_file_and_its_kind(self):
        answer = gate.decide("photo.png")
        self.assertEqual(answer["name"], "photo.png")
        self.assertEqual(answer["kind"], "image")

    def test_the_line_is_the_reason(self):
        answer = gate.decide("setup.exe")
        self.assertEqual(gate.describe(answer), answer["reason"])

    def test_describe_needs_an_answer(self):
        with self.assertRaises(ValueError):
            gate.describe({"action": "open"})


if __name__ == "__main__":
    unittest.main()
