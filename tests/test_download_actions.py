"""A button press moves the download only when the panel offered that button."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import download_actions as actions  # noqa: E402
import download_flow as flow  # noqa: E402
import download_panel as panel  # noqa: E402


def started(name="setup.exe"):
    return flow.begin(name, "https://example.test/x")


def scanned(verdict="good"):
    return flow.attach_verdict(started(), verdict)


class OfferedTests(unittest.TestCase):
    def test_open_is_offered_on_an_allowed_record(self):
        allowed = flow.answer(scanned(), True)
        self.assertTrue(actions.offered(allowed, panel.OPEN))

    def test_open_is_not_offered_while_waiting_for_a_scan(self):
        self.assertFalse(actions.offered(started(), panel.OPEN))

    def test_scan_is_offered_while_waiting_for_a_scan(self):
        self.assertTrue(actions.offered(started(), panel.SCAN))

    def test_scan_is_not_offered_on_an_allowed_record(self):
        allowed = flow.answer(scanned(), True)
        self.assertFalse(actions.offered(allowed, panel.SCAN))

    def test_an_empty_action_is_refused(self):
        with self.assertRaises(ValueError):
            actions.offered(started(), "  ")


class PressTests(unittest.TestCase):
    def test_pressing_open_after_a_good_scan_allows_the_file(self):
        allowed = actions.press(scanned(), panel.OPEN)
        self.assertEqual(flow.state_of(allowed), flow.ALLOWED)
        self.assertTrue(flow.may_open(allowed))

    def test_pressing_refuse_while_being_asked_refuses_the_file(self):
        refused = actions.press(started("blob"), panel.REFUSE)
        self.assertEqual(flow.state_of(refused), flow.REFUSED)

    def test_pressing_refuse_on_an_allowed_file_refuses_it(self):
        allowed = flow.answer(scanned(), True)
        refused = actions.press(allowed, panel.REFUSE)
        self.assertEqual(flow.state_of(refused), flow.REFUSED)

    def test_pressing_open_while_waiting_for_a_scan_is_refused(self):
        with self.assertRaises(ValueError):
            actions.press(started(), panel.OPEN)

    def test_pressing_open_on_a_refused_record_is_refused(self):
        with self.assertRaises(ValueError):
            actions.press(flow.attach_verdict(started(), "bad"), panel.OPEN)

    def test_an_unknown_action_is_refused(self):
        with self.assertRaises(ValueError):
            actions.press(started(), "delete")

    def test_an_action_must_be_text(self):
        with self.assertRaises(ValueError):
            actions.press(started(), None)


class ScanTests(unittest.TestCase):
    def test_asking_for_a_scan_leaves_the_download_waiting(self):
        after = actions.press(started(), panel.SCAN)
        self.assertEqual(flow.state_of(after), flow.WAITING_SCAN)

    def test_asking_for_a_scan_is_recorded_as_a_step(self):
        after = actions.press(started(), panel.SCAN)
        self.assertIn("scan:requested", after["steps"])

    def test_asking_for_a_scan_does_not_open_anything(self):
        after = actions.press(started(), panel.SCAN)
        self.assertFalse(flow.may_open(after))

    def test_the_original_record_is_not_changed_by_a_scan_request(self):
        record = started()
        actions.press(record, panel.SCAN)
        self.assertNotIn("scan:requested", record["steps"])

    def test_the_verdict_is_what_moves_a_scanned_download(self):
        asked = actions.press(started(), panel.SCAN)
        moved = actions.open_after_scan(asked, "good")
        self.assertEqual(flow.state_of(moved), flow.WAITING_OWNER)

    def test_a_bad_verdict_refuses_the_download(self):
        asked = actions.press(started(), panel.SCAN)
        moved = actions.open_after_scan(asked, "bad")
        self.assertEqual(flow.state_of(moved), flow.REFUSED)


class QuietPressTests(unittest.TestCase):
    def test_dismissing_a_refused_download_keeps_it_refused(self):
        refused = flow.attach_verdict(started(), "bad")
        after = actions.press(refused, panel.DISMISS)
        self.assertEqual(flow.state_of(after), flow.REFUSED)
        self.assertIn("dismissed", after["steps"])

    def test_dismiss_is_not_offered_on_an_allowed_record(self):
        allowed = flow.answer(scanned(), True)
        with self.assertRaises(ValueError):
            actions.press(allowed, panel.DISMISS)

    def test_waiting_on_a_pending_record_keeps_it_pending(self):
        pending = {"name": "x.bin", "source": "https://example.test/x", "size": None,
                   "verdict": None, "state": flow.PENDING, "steps": [], "reason": "سبب."}
        after = actions.press(pending, panel.WAIT)
        self.assertEqual(flow.state_of(after), flow.PENDING)
        self.assertIn("waited", after["steps"])

    def test_wait_is_not_offered_on_an_allowed_record(self):
        allowed = flow.answer(scanned(), True)
        with self.assertRaises(ValueError):
            actions.press(allowed, panel.WAIT)


if __name__ == "__main__":
    unittest.main()
