"""A download is recorded with its source, and only the owner's answer opens it."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import download_flow as flow  # noqa: E402


class BeginTests(unittest.TestCase):
    def test_a_document_is_allowed_when_the_owner_chooses(self):
        record = flow.begin("report.pdf", "https://example.test/report.pdf")
        self.assertEqual(flow.state_of(record), flow.ALLOWED)

    def test_an_executable_waits_for_a_scan(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        self.assertEqual(flow.state_of(record), flow.WAITING_SCAN)

    def test_an_unknown_kind_waits_for_the_owner(self):
        record = flow.begin("blob", "https://example.test/blob")
        self.assertEqual(flow.state_of(record), flow.WAITING_OWNER)

    def test_a_name_is_required(self):
        with self.assertRaises(ValueError):
            flow.begin("  ", "https://example.test/x")

    def test_a_source_is_required(self):
        with self.assertRaises(ValueError):
            flow.begin("report.pdf", "")

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            flow.begin("report.pdf", "https://example.test/x", -1)

    def test_a_boolean_is_not_a_size(self):
        with self.assertRaises(ValueError):
            flow.begin("report.pdf", "https://example.test/x", True)

    def test_a_size_over_the_limit_is_asked_about(self):
        record = flow.begin("report.pdf", "https://example.test/x", flow.LIMIT_BYTES + 1)
        self.assertEqual(flow.state_of(record), flow.WAITING_OWNER)
        self.assertIn("size_over_limit", record["steps"])

    def test_a_size_at_the_limit_is_not_asked_about(self):
        record = flow.begin("report.pdf", "https://example.test/x", flow.LIMIT_BYTES)
        self.assertEqual(flow.state_of(record), flow.ALLOWED)

    def test_the_source_is_kept_with_the_download(self):
        record = flow.begin("report.pdf", "  https://example.test/x  ")
        self.assertEqual(record["source"], "https://example.test/x")

    def test_the_gate_step_is_recorded(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        self.assertEqual(record["steps"], ["gate:review"])


class VerdictTests(unittest.TestCase):
    def test_a_good_verdict_does_not_open_an_executable(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        after = flow.attach_verdict(record, "good")
        self.assertEqual(flow.state_of(after), flow.WAITING_OWNER)
        self.assertFalse(flow.may_open(after))

    def test_a_bad_verdict_refuses(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        after = flow.attach_verdict(record, "bad")
        self.assertEqual(flow.state_of(after), flow.REFUSED)
        self.assertFalse(flow.may_open(after))

    def test_the_verdict_is_kept(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        self.assertEqual(flow.attach_verdict(record, "GOOD")["verdict"], "good")

    def test_a_verdict_on_a_record_not_waiting_for_one_is_refused(self):
        record = flow.begin("report.pdf", "https://example.test/x")
        with self.assertRaises(ValueError):
            flow.attach_verdict(record, "good")

    def test_an_unknown_verdict_word_is_refused(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        with self.assertRaises(ValueError):
            flow.attach_verdict(record, "maybe")

    def test_the_original_record_is_not_changed(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        flow.attach_verdict(record, "good")
        self.assertEqual(flow.state_of(record), flow.WAITING_SCAN)
        self.assertIsNone(record["verdict"])

    def test_both_steps_are_kept(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        after = flow.attach_verdict(record, "good")
        self.assertEqual(after["steps"], ["gate:review", "scan:ask"])


class AnswerTests(unittest.TestCase):
    def test_yes_after_a_good_scan_allows_the_file(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        after = flow.answer(flow.attach_verdict(record, "good"), True)
        self.assertEqual(flow.state_of(after), flow.ALLOWED)
        self.assertTrue(flow.may_open(after))

    def test_no_after_a_good_scan_refuses_the_file(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        after = flow.answer(flow.attach_verdict(record, "good"), False)
        self.assertEqual(flow.state_of(after), flow.REFUSED)

    def test_the_owner_is_asked_about_an_unknown_kind_and_can_say_no(self):
        record = flow.begin("blob", "https://example.test/blob")
        after = flow.answer(record, False)
        self.assertEqual(flow.state_of(after), flow.REFUSED)

    def test_an_answer_is_not_taken_while_waiting_for_a_scan(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        with self.assertRaises(ValueError):
            flow.answer(record, True)

    def test_an_answer_is_not_taken_twice(self):
        record = flow.begin("blob", "https://example.test/blob")
        once = flow.answer(record, True)
        with self.assertRaises(ValueError):
            flow.answer(once, False)

    def test_an_answer_must_be_a_boolean(self):
        record = flow.begin("blob", "https://example.test/blob")
        with self.assertRaises(ValueError):
            flow.answer(record, "yes")

    def test_a_refused_record_is_not_opened(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        self.assertFalse(flow.may_open(flow.attach_verdict(record, "bad")))


class DescribeTests(unittest.TestCase):
    def test_every_state_has_a_line(self):
        record = flow.begin("setup.exe", "https://example.test/setup.exe")
        self.assertIn("setup.exe", flow.describe(record))

    def test_a_description_needs_a_decision(self):
        with self.assertRaises(ValueError):
            flow.describe({})

    def test_a_state_needs_a_record(self):
        with self.assertRaises(ValueError):
            flow.state_of("setup.exe")


if __name__ == "__main__":
    unittest.main()
