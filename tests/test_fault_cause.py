"""Why it broke, with a confidence, and never a guess dressed as an answer."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import fault_cause as cause


def place(component="engine.service", kind="service"):
    return {"kind": kind, "component": component, "where": None, "located": True}


class NoSpaceTests(unittest.TestCase):
    def test_no_space_in_the_journal_is_a_high_cause(self):
        answer = cause.explain(place("/"), {"journal": ["No space left on device"]})
        self.assertEqual(answer["confidence"], cause.HIGH)

    def test_the_no_space_cause_names_the_component(self):
        answer = cause.explain(place("/home", "mount"), {"journal": ["no space left on device"]})
        self.assertIn("/home", answer["cause"])

    def test_the_no_space_step_is_read_only(self):
        answer = cause.explain(place("/"), {"journal": ["No space left on device"]})
        self.assertNotIn("rm ", answer["next_step"])

    def test_the_case_of_the_journal_does_not_matter(self):
        answer = cause.explain(place("/"), {"journal": ["NO SPACE LEFT ON DEVICE"]})
        self.assertEqual(answer["confidence"], cause.HIGH)


class PortTests(unittest.TestCase):
    def test_a_busy_port_is_a_high_cause_for_a_service(self):
        answer = cause.explain(place(), {"journal": ["bind() failed: Address already in use"]})
        self.assertEqual(answer["confidence"], cause.HIGH)

    def test_the_port_cause_says_the_port_is_taken(self):
        answer = cause.explain(place(), {"journal": ["Address already in use"]})
        self.assertIn("البورت", answer["cause"])

    def test_a_busy_port_on_a_package_is_not_a_service_cause(self):
        answer = cause.explain(place("openssl", "package"), {"journal": ["Address already in use"]})
        self.assertEqual(answer["confidence"], cause.UNKNOWN)


class DependencyTests(unittest.TestCase):
    def test_a_broken_dependency_is_a_high_cause_for_a_package(self):
        answer = cause.explain(place("openssl", "package"), {"broken_dependency": "libssl3"})
        self.assertEqual(answer["confidence"], cause.HIGH)

    def test_the_broken_dependency_is_named(self):
        answer = cause.explain(place("openssl", "package"), {"broken_dependency": "libssl3"})
        self.assertIn("libssl3", answer["cause"])

    def test_a_failed_dependency_unit_is_a_high_cause_for_a_service(self):
        answer = cause.explain(place(), {"failed_dependency": "network.target"})
        self.assertEqual(answer["confidence"], cause.HIGH)

    def test_the_failed_dependency_is_named(self):
        answer = cause.explain(place(), {"failed_dependency": "network.target"})
        self.assertIn("network.target", answer["cause"])

    def test_a_dependency_on_a_package_place_is_not_used(self):
        answer = cause.explain(place("openssl", "package"), {"failed_dependency": "network.target"})
        self.assertEqual(answer["confidence"], cause.UNKNOWN)


class WeakerTests(unittest.TestCase):
    def test_a_refused_permission_is_a_medium_cause(self):
        answer = cause.explain(place(), {"journal": ["Permission denied: /run/engine.sock"]})
        self.assertEqual(answer["confidence"], cause.MEDIUM)

    def test_a_recent_config_change_is_a_medium_cause(self):
        answer = cause.explain(place(), {"config_changed": True})
        self.assertEqual(answer["confidence"], cause.MEDIUM)

    def test_a_high_cause_beats_a_medium_one(self):
        answer = cause.explain(place(), {"journal": ["Address already in use", "Permission denied"]})
        self.assertEqual(answer["confidence"], cause.HIGH)

    def test_the_medium_cause_is_not_called_certain(self):
        answer = cause.explain(place(), {"config_changed": True})
        self.assertFalse(cause.is_certain(answer))


class UnknownTests(unittest.TestCase):
    def test_no_evidence_is_an_unknown_cause(self):
        self.assertEqual(cause.explain(place(), {})["confidence"], cause.UNKNOWN)

    def test_an_unknown_cause_says_it_does_not_know(self):
        self.assertIn("مش عارف", cause.explain(place(), {})["cause"])

    def test_an_unknown_cause_carries_a_hint(self):
        self.assertTrue(cause.explain(place(), {})["hint"])

    def test_an_unknown_cause_carries_a_safe_next_step(self):
        answer = cause.explain(place(), {})
        self.assertIn("سجل", answer["next_step"])

    def test_an_unknown_cause_lists_no_rule(self):
        self.assertEqual(cause.explain(place(), {})["rules"], [])

    def test_an_unfamiliar_journal_line_is_not_forced_into_a_cause(self):
        answer = cause.explain(place(), {"journal": ["starting engine", "engine stopped"]})
        self.assertEqual(answer["confidence"], cause.UNKNOWN)

    def test_a_place_that_is_not_a_dict_is_refused(self):
        with self.assertRaises(ValueError):
            cause.explain("engine.service")

    def test_bad_evidence_is_refused(self):
        with self.assertRaises(ValueError):
            cause.explain(place(), ["journal"])

    def test_a_missing_component_is_still_honest(self):
        answer = cause.explain({"kind": "unknown"}, {"journal": ["No space left on device"]})
        self.assertEqual(answer["confidence"], cause.HIGH)


class TieTests(unittest.TestCase):
    def test_two_high_causes_together_lower_the_confidence(self):
        answer = cause.explain(place(), {"journal": ["No space left on device", "Address already in use"]})
        self.assertEqual(answer["confidence"], cause.LOW)

    def test_two_high_causes_are_both_listed(self):
        answer = cause.explain(place(), {"journal": ["No space left on device", "Address already in use"]})
        self.assertEqual(len(answer["causes"]), 2)

    def test_a_tie_is_not_called_certain(self):
        answer = cause.explain(place(), {"journal": ["No space left on device", "Address already in use"]})
        self.assertFalse(cause.is_certain(answer))

    def test_a_tie_says_more_than_one_explanation_fits(self):
        answer = cause.explain(place(), {"journal": ["No space left on device", "Address already in use"]})
        self.assertIn("أكتر من سبب", answer["cause"])


class AllTests(unittest.TestCase):
    def test_explain_all_returns_one_cause_per_place(self):
        answer = cause.explain_all([place(), place("openssl", "package")],
                                   by_component={"openssl": {"broken_dependency": "libssl3"}})
        self.assertEqual(len(answer["causes"]), 2)

    def test_explain_all_names_the_unnamed(self):
        answer = cause.explain_all([place()])
        self.assertEqual(len(answer["unnamed"]), 1)

    def test_explain_all_separates_the_named(self):
        answer = cause.explain_all([place()], {"journal": ["Address already in use"]})
        self.assertEqual(len(answer["named"]), 1)

    def test_explain_all_keeps_the_component_on_each_cause(self):
        answer = cause.explain_all([place()])
        self.assertEqual(answer["causes"][0]["component"], "engine.service")

    def test_explain_all_refuses_a_non_list(self):
        with self.assertRaises(ValueError):
            cause.explain_all("engine.service")

    def test_a_report_line_for_no_causes_says_so(self):
        self.assertIn("مفيش", cause.describe([]))

    def test_a_report_line_counts_the_named(self):
        answer = cause.explain_all([place()], {"journal": ["Address already in use"]})
        self.assertIn("اتحدد", answer["line"])

    def test_a_report_line_of_only_unknowns_says_so(self):
        answer = cause.explain_all([place()])
        self.assertIn("مش معروف", answer["line"])


class SafetyTests(unittest.TestCase):
    def test_the_labels_are_arabic(self):
        for level in cause.CONFIDENCES:
            self.assertTrue(cause.LABELS[level])

    def test_the_module_runs_nothing(self):
        source = (LIB / "fault_cause.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        evidence = {"journal": ["Address already in use"]}
        self.assertEqual(cause.explain(place(), evidence), cause.explain(place(), evidence))

    def test_the_evidence_is_not_changed(self):
        evidence = {"journal": ["Address already in use"]}
        before = repr(evidence)
        cause.explain(place(), evidence)
        self.assertEqual(repr(evidence), before)

    def test_is_certain_is_false_for_junk(self):
        self.assertFalse(cause.is_certain(None))
        self.assertFalse(cause.is_certain({}))


if __name__ == "__main__":
    unittest.main()
