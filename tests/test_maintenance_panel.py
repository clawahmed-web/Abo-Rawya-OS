"""The maintenance screen, as data the window can draw."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import maintenance_panel as panel


def detection(faults=(), gaps=(), line="فيه عطل."):
    return {"verdict": "fault" if faults else "quiet", "faults": list(faults),
            "noise": [], "gaps": list(gaps), "line": line}


def fault(component="engine.service"):
    return {"kind": "fault", "component": component, "reason": "الخدمة {} فاشلة.".format(component)}


def location(locations=(), unread=()):
    return {"locations": list(locations), "placed": [], "unplaced": [], "unread": list(unread)}


def place(component="engine.service", located=True):
    return {"kind": "service" if located else "unknown", "component": component,
            "where": "/etc/x" if located else None, "located": located}


def causes(entries=(), unnamed=()):
    return {"causes": list(entries), "named": [], "unnamed": list(unnamed)}


def cause(component="engine.service", confidence="high"):
    return {"component": component, "cause": "سبب", "confidence": confidence, "label": "عالي",
            "next_step": "اقرا"}


class ShapeTests(unittest.TestCase):
    def test_the_screen_has_a_title(self):
        self.assertEqual(panel.build(detection())["title"], panel.TITLE)

    def test_the_screen_has_rows(self):
        self.assertTrue(panel.build(detection())["rows"])

    def test_the_screen_has_buttons(self):
        self.assertTrue(panel.build(detection())["buttons"])

    def test_every_row_has_a_label_and_a_state(self):
        for row in panel.build(detection([fault()]))["rows"]:
            self.assertTrue(row["label"])
            self.assertIn(row["state"], panel.STATES)

    def test_every_row_has_an_arabic_state_label(self):
        for row in panel.build(detection([fault()]))["rows"]:
            self.assertTrue(row["state_label"])

    def test_no_input_is_refused(self):
        with self.assertRaises(ValueError):
            panel.build()

    def test_the_height_follows_the_rows(self):
        small = panel.build(detection())["height_hint"]
        bigger = panel.build(detection([fault()]), attempts={"attempts": [{"action": "a", "verdict": "done"}],
                                                             "stopped": False})["height_hint"]
        self.assertGreater(bigger, small)


class StateTests(unittest.TestCase):
    def test_a_fault_makes_the_screen_a_problem(self):
        self.assertEqual(panel.build(detection([fault()]))["state"], panel.PROBLEM)

    def test_a_quiet_machine_is_fine(self):
        self.assertEqual(panel.build(detection())["state"], panel.OK)

    def test_a_gap_without_a_fault_is_unknown(self):
        self.assertEqual(panel.build(detection(gaps=["الأقراص مش مقروءة"]))["state"], panel.UNKNOWN)

    def test_a_fault_beats_a_gap(self):
        self.assertEqual(panel.build(detection([fault()], gaps=["أ"]))["state"], panel.PROBLEM)

    def test_is_problem_is_true_only_for_a_fault(self):
        self.assertTrue(panel.is_problem(panel.build(detection([fault()]))))

    def test_is_problem_is_false_when_quiet(self):
        self.assertFalse(panel.is_problem(panel.build(detection())))

    def test_is_problem_is_false_for_junk(self):
        self.assertFalse(panel.is_problem(None))


class RowTests(unittest.TestCase):
    def rows(self, built):
        return {row["label"]: row for row in built["rows"]}

    def test_the_fault_count_is_shown(self):
        self.assertEqual(self.rows(panel.build(detection([fault(), fault("b")])))[panel.ROW_FAULTS]["value"], "2")

    def test_the_known_places_are_counted_against_the_faults(self):
        built = panel.build(detection([fault()]), location([place()]))
        self.assertEqual(self.rows(built)[panel.ROW_PLACES]["value"], "1/1")

    def test_an_unplaced_fault_leaves_the_place_row_on_attention(self):
        built = panel.build(detection([fault()]), location([place(located=False)]))
        self.assertEqual(self.rows(built)[panel.ROW_PLACES]["state"], panel.ATTENTION)

    def test_the_known_causes_are_counted(self):
        built = panel.build(detection([fault()]), None, causes([cause()]))
        self.assertEqual(self.rows(built)[panel.ROW_CAUSES]["value"], "1/1")

    def test_an_unknown_cause_is_not_counted_as_known(self):
        built = panel.build(detection([fault()]), None, causes([cause(confidence="unknown")]))
        self.assertEqual(self.rows(built)[panel.ROW_CAUSES]["value"], "0/1")

    def test_the_unknown_row_counts_gaps_and_unread(self):
        built = panel.build(detection(gaps=["أ"]), location(unread=["ب"]))
        self.assertEqual(self.rows(built)[panel.ROW_UNKNOWN]["value"], "2")

    def test_the_unknown_row_is_unknown_when_it_has_any(self):
        built = panel.build(detection(gaps=["أ"]))
        self.assertEqual(self.rows(built)[panel.ROW_UNKNOWN]["state"], panel.UNKNOWN)

    def test_no_attempts_says_so(self):
        built = panel.build(detection(), attempts={"attempts": [], "stopped": False})
        self.assertEqual(self.rows(built)[panel.ROW_ATTEMPTS]["value"], panel.NO_ATTEMPTS)

    def test_the_last_attempt_is_shown(self):
        built = panel.build(detection(), attempts={"attempts": [{"action": "restart_service", "verdict": "failed"}],
                                                   "stopped": False})
        self.assertIn("restart_service", self.rows(built)[panel.ROW_ATTEMPTS]["value"])

    def test_a_stopped_loop_is_shown_as_problem(self):
        built = panel.build(detection(), attempts={"attempts": [], "stopped": True})
        self.assertEqual(self.rows(built)[panel.ROW_STOPPED]["state"], panel.PROBLEM)


class ButtonTests(unittest.TestCase):
    def test_the_buttons_are_show_copy_close(self):
        ids = [button["id"] for button in panel.build(detection())["buttons"]]
        self.assertEqual(ids, [panel.SHOW_REPORT, panel.COPY_REPORT, panel.CLOSE])

    def test_the_report_button_is_disabled_without_a_report(self):
        buttons = {button["id"]: button for button in panel.build(detection())["buttons"]}
        self.assertFalse(buttons[panel.SHOW_REPORT]["enabled"])

    def test_the_report_button_is_enabled_with_a_report(self):
        buttons = {button["id"]: button for button in panel.build(detection(), report={"headline": "س"})["buttons"]}
        self.assertTrue(buttons[panel.SHOW_REPORT]["enabled"])

    def test_the_close_button_is_always_enabled(self):
        buttons = {button["id"]: button for button in panel.build(detection())["buttons"]}
        self.assertTrue(buttons[panel.CLOSE]["enabled"])

    def test_a_fix_button_is_refused(self):
        self.assertFalse(panel.check_button({"id": "show_report", "label": "أصلح العطل"})["ok"])

    def test_a_restart_button_is_refused(self):
        self.assertFalse(panel.check_button({"id": "close", "label": "شغّل الخدمة"})["ok"])

    def test_an_unknown_button_id_is_refused(self):
        self.assertFalse(panel.check_button({"id": "delete_all", "label": "اقفل"})["ok"])

    def test_a_real_button_passes(self):
        self.assertTrue(panel.check_button({"id": panel.CLOSE, "label": panel.BUTTON_LABELS[panel.CLOSE]})["ok"])

    def test_check_button_refuses_junk(self):
        with self.assertRaises(ValueError):
            panel.check_button(None)


class LineTests(unittest.TestCase):
    def test_the_line_carries_the_state_label(self):
        self.assertIn(panel.STATE_LABELS[panel.PROBLEM], panel.build(detection([fault()]))["line"])

    def test_describe_returns_the_line(self):
        self.assertTrue(panel.describe(panel.build(detection())))

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            panel.describe(None)


class SafetyTests(unittest.TestCase):
    def test_the_module_draws_nothing(self):
        source = (LIB / "maintenance_panel.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "tkinter", "PyQt", "systemctl restart"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = panel.build(detection([fault()]))
        second = panel.build(detection([fault()]))
        self.assertEqual(first["line"], second["line"])

    def test_the_states_are_named(self):
        self.assertEqual(panel.STATES, ("ok", "attention", "problem", "unknown"))


if __name__ == "__main__":
    unittest.main()
