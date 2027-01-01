"""The download panel offers the open button only when the record allows it."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import download_flow as flow  # noqa: E402
import download_panel as panel  # noqa: E402


def record(state, name="setup.exe", size=None, reason="سبب."):
    return {"name": name, "source": "https://example.test/x", "size": size,
            "verdict": None, "state": state, "steps": [], "reason": reason}


class ButtonTests(unittest.TestCase):
    def test_a_record_waiting_for_a_scan_offers_only_the_scanner(self):
        actions = [b["action"] for b in panel.buttons(record(flow.WAITING_SCAN))]
        self.assertEqual(actions, [panel.SCAN])

    def test_a_record_waiting_for_a_scan_has_no_open_button(self):
        self.assertFalse(panel.has_open(record(flow.WAITING_SCAN)))

    def test_a_record_waiting_for_the_owner_offers_open_and_refuse(self):
        actions = [b["action"] for b in panel.buttons(record(flow.WAITING_OWNER))]
        self.assertEqual(actions, [panel.OPEN, panel.REFUSE])

    def test_while_the_owner_is_asked_the_default_is_to_refuse(self):
        self.assertEqual(panel.default_action(record(flow.WAITING_OWNER)), panel.REFUSE)

    def test_an_allowed_record_opens_by_default(self):
        self.assertEqual(panel.default_action(record(flow.ALLOWED)), panel.OPEN)

    def test_a_refused_record_offers_no_open_button(self):
        self.assertFalse(panel.has_open(record(flow.REFUSED)))

    def test_a_refused_record_offers_only_dismiss(self):
        actions = [b["action"] for b in panel.buttons(record(flow.REFUSED))]
        self.assertEqual(actions, [panel.DISMISS])

    def test_a_pending_record_offers_only_wait(self):
        actions = [b["action"] for b in panel.buttons(record(flow.PENDING))]
        self.assertEqual(actions, [panel.WAIT])

    def test_exactly_one_button_is_default(self):
        for state in (flow.PENDING, flow.WAITING_SCAN, flow.WAITING_OWNER,
                      flow.ALLOWED, flow.REFUSED):
            defaults = [b for b in panel.buttons(record(state)) if b["default"]]
            self.assertEqual(len(defaults), 1, state)

    def test_every_button_carries_a_label(self):
        for state in (flow.WAITING_SCAN, flow.WAITING_OWNER, flow.ALLOWED, flow.REFUSED):
            for button in panel.buttons(record(state)):
                self.assertTrue(button["label"].strip())


class StateTests(unittest.TestCase):
    def test_every_state_has_an_arabic_label(self):
        for state in (flow.PENDING, flow.WAITING_SCAN, flow.WAITING_OWNER,
                      flow.ALLOWED, flow.REFUSED):
            self.assertTrue(panel.state_label(record(state)).strip())

    def test_an_unknown_state_is_refused(self):
        with self.assertRaises(ValueError):
            panel.state_label(record("something_else"))

    def test_a_missing_record_is_refused(self):
        with self.assertRaises(ValueError):
            panel.view({})

    def test_a_state_line_matches_the_state(self):
        self.assertEqual(panel.state_label(record(flow.REFUSED)), panel.STATE_LABEL[flow.REFUSED])


class SizeTests(unittest.TestCase):
    def test_a_known_size_in_gigabytes(self):
        self.assertEqual(panel.size_line(2 * 1024 ** 3), "2 جيجا")

    def test_a_known_size_in_megabytes(self):
        self.assertEqual(panel.size_line(1024 ** 2), "1 ميجا")

    def test_a_size_with_a_fraction_keeps_one_digit(self):
        self.assertEqual(panel.size_line(int(1.5 * 1024 ** 2)), "1.5 ميجا")

    def test_a_small_size_is_in_bytes(self):
        self.assertEqual(panel.size_line(900), "900 بايت")

    def test_an_unknown_size_says_so(self):
        self.assertEqual(panel.size_line(None), panel.UNKNOWN_SIZE)

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            panel.size_line(-1)


class ViewTests(unittest.TestCase):
    def test_the_title_carries_the_file_name(self):
        self.assertIn("setup.exe", panel.view(record(flow.WAITING_SCAN))["title"])

    def test_the_view_carries_the_gate_reason(self):
        self.assertEqual(panel.view(record(flow.WAITING_SCAN))["reason"], "سبب.")

    def test_a_record_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            panel.view(record(flow.WAITING_SCAN, name=""))

    def test_the_view_never_opens_a_record_that_is_waiting_for_a_scan(self):
        self.assertFalse(panel.view(record(flow.WAITING_SCAN))["has_open"])

    def test_a_real_allowed_flow_opens(self):
        started = flow.begin("setup.exe", "https://example.test/setup.exe")
        allowed = flow.answer(flow.attach_verdict(started, "good"), True)
        self.assertTrue(panel.view(allowed)["has_open"])

    def test_a_real_refused_flow_does_not_open(self):
        started = flow.begin("setup.exe", "https://example.test/setup.exe")
        refused = flow.attach_verdict(started, "bad")
        self.assertFalse(panel.view(refused)["has_open"])


if __name__ == "__main__":
    unittest.main()
