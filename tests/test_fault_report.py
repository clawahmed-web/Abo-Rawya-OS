"""The fault report the owner reads and forwards, in Arabic."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import fault_report as report


def detection(faults=(), gaps=()):
    return {"verdict": "fault" if faults else "quiet", "faults": list(faults),
            "noise": [], "gaps": list(gaps), "line": "سطر"}


def fault(component):
    return {"kind": "fault", "component": component, "reason": "الخدمة {} فاشلة.".format(component)}


def location(entries=(), unread=(), unplaced=()):
    return {"locations": list(entries), "placed": [], "unplaced": list(unplaced), "unread": list(unread)}


def place(component, where=None, located=True):
    return {"kind": "service" if located else "unknown", "component": component,
            "where": where, "located": located}


def causes(entries=(), unnamed=()):
    return {"causes": list(entries), "named": [], "unnamed": list(unnamed)}


def cause(component, text="السبب واضح.", confidence="high", label="عالي", step="اقرا السجل."):
    return {"component": component, "cause": text, "confidence": confidence, "label": label,
            "next_step": step}


class QuietTests(unittest.TestCase):
    def test_a_quiet_detection_has_no_entries(self):
        self.assertEqual(report.build(detection())["entries"], [])

    def test_a_quiet_detection_says_so_in_the_headline(self):
        self.assertEqual(report.build(detection())["headline"], report.NO_FAULT)

    def test_a_quiet_detection_needs_nothing_from_the_owner(self):
        self.assertFalse(report.build(detection())["needs_owner"])

    def test_a_quiet_forward_line_says_no_fault(self):
        self.assertIn("مفيش عطل", report.build(detection())["forward_line"])

    def test_a_quiet_report_still_has_the_sections(self):
        text = report.build(detection())["text"]
        self.assertIn(report.SECTION_UNKNOWN, text)
        self.assertIn(report.SECTION_OWNER, text)


class EntryTests(unittest.TestCase):
    def build(self):
        return report.build(detection([fault("engine.service")]),
                            location([place("engine.service", "/etc/systemd/system/engine.service")]),
                            causes([cause("engine.service")]))

    def test_one_fault_is_one_entry(self):
        self.assertEqual(len(self.build()["entries"]), 1)

    def test_the_place_is_in_the_entry(self):
        self.assertEqual(self.build()["entries"][0]["where"], "/etc/systemd/system/engine.service")

    def test_the_cause_is_in_the_entry(self):
        self.assertIn("السبب واضح", self.build()["entries"][0]["cause"])

    def test_the_confidence_is_kept(self):
        self.assertEqual(self.build()["entries"][0]["confidence"], "high")

    def test_the_text_names_the_component(self):
        self.assertIn("engine.service", self.build()["text"])

    def test_the_text_has_the_title(self):
        self.assertIn(report.TITLE, self.build()["text"])

    def test_a_fault_needs_the_owner_word(self):
        self.assertTrue(self.build()["needs_owner"])

    def test_the_text_says_a_repair_needs_the_owner(self):
        self.assertIn(report.NEEDS_OWNER, self.build()["text"])

    def test_the_report_never_claims_a_repair_happened(self):
        self.assertNotIn("اتصلح", self.build()["text"])

    def test_entries_keep_the_order_of_the_faults(self):
        built = report.build(detection([fault("a"), fault("b")]))
        self.assertEqual([entry["component"] for entry in built["entries"]], ["a", "b"])

    def test_the_time_is_printed_when_given(self):
        built = report.build(detection([fault("a")]), when="٣١ ديسمبر ٩:٤٠ ص")
        self.assertIn("٣١ ديسمبر", built["text"])

    def test_the_time_is_optional(self):
        self.assertNotIn("الوقت:", report.build(detection([fault("a")]))["text"])


class MissingPieceTests(unittest.TestCase):
    def test_a_fault_without_a_place_says_the_place_is_unknown(self):
        built = report.build(detection([fault("ghost")]), location([place("ghost", None, located=False)]))
        self.assertEqual(built["entries"][0]["where"], report.UNKNOWN_PLACE)

    def test_a_fault_without_a_cause_says_the_cause_is_unknown(self):
        built = report.build(detection([fault("ghost")]), causes([]))
        self.assertEqual(built["entries"][0]["cause"], report.UNKNOWN_CAUSE)

    def test_a_missing_location_report_does_not_break_the_page(self):
        built = report.build(detection([fault("ghost")]))
        self.assertEqual(len(built["entries"]), 1)

    def test_a_missing_cause_report_does_not_break_the_page(self):
        built = report.build(detection([fault("ghost")]), location([place("ghost", "/x")]))
        self.assertEqual(built["counts"]["caused"], 0)

    def test_the_place_count_is_honest(self):
        built = report.build(detection([fault("a"), fault("b")]),
                             location([place("a", "/x"), place("b", None, located=False)]))
        self.assertEqual(built["counts"]["placed"], 1)

    def test_a_short_location_list_falls_back_to_the_component(self):
        built = report.build(detection([fault("a"), fault("b")]), location([place("b", "/y")]))
        self.assertEqual(built["entries"][1]["where"], "/y")


class UnknownTests(unittest.TestCase):
    def test_an_unread_source_is_listed_as_unknown(self):
        built = report.build(detection([], ["الخدمات مش مقروءة"]))
        self.assertTrue(any("الخدمات مش مقروءة" in item for item in built["unknown"]))

    def test_an_unplaced_component_is_listed_as_unknown(self):
        built = report.build(detection([fault("ghost")]),
                             location([], unplaced=[place("ghost", None, located=False)]))
        self.assertTrue(any("مكان مش معروف" in item for item in built["unknown"]))

    def test_an_unnamed_cause_is_listed_as_unknown(self):
        built = report.build(detection([fault("ghost")]), None, causes([], unnamed=[cause("ghost")]))
        self.assertTrue(any("سبب مش معروف" in item for item in built["unknown"]))

    def test_the_unknown_section_counts_them(self):
        built = report.build(detection([], ["أ", "ب"]))
        self.assertEqual(built["counts"]["unknown"], 2)

    def test_the_unknown_section_is_printed(self):
        built = report.build(detection([], ["مصدر مش مقروء: الأقراص"]))
        self.assertIn("مصدر مش مقروء: الأقراص", built["text"])

    def test_an_empty_unknown_section_says_so(self):
        self.assertIn("مفيش فجوة معروفة", report.build(detection())["text"])


class StepTests(unittest.TestCase):
    def test_the_step_is_in_the_text(self):
        built = report.build(detection([fault("a")]), location([place("a", "/x")]),
                             causes([cause("a", step="اقرا سجل الوحدة.")]))
        self.assertIn("اقرا سجل الوحدة.", built["text"])

    def test_a_repeated_step_is_listed_once(self):
        built = report.build(detection([fault("a"), fault("b")]),
                             location([place("a", "/x"), place("b", "/y")]),
                             causes([cause("a", step="اقرا السجل."), cause("b", step="اقرا السجل.")]))
        self.assertEqual(built["steps"], ["اقرا السجل."])

    def test_no_steps_means_no_step_line(self):
        self.assertEqual(report.build(detection([fault("a")]))["steps"], [])


class SecretTests(unittest.TestCase):
    def test_a_line_with_a_token_is_dropped(self):
        self.assertEqual(report.scrub("auth token=abc123"), report.SCRUBBED)

    def test_a_line_with_a_password_is_dropped(self):
        self.assertEqual(report.scrub("password: hunter2"), report.SCRUBBED)

    def test_a_normal_line_survives(self):
        self.assertEqual(report.scrub("الخدمة فاشلة"), "الخدمة فاشلة")

    def test_a_secret_inside_a_cause_is_dropped_from_the_page(self):
        built = report.build(detection([fault("a")]), location([place("a", "/x")]),
                             causes([cause("a", text="السبب: secret=abc")]))
        self.assertNotIn("secret=abc", built["text"])

    def test_a_clean_report_passes_the_clean_check(self):
        built = report.build(detection([fault("a")]), location([place("a", "/x")]), causes([cause("a")]))
        self.assertTrue(report.is_clean(built))

    def test_a_report_with_a_leak_fails_the_clean_check(self):
        built = report.build(detection([fault("a")]))
        built["text"] += "\napi_key=abc"
        self.assertFalse(report.is_clean(built))

    def test_junk_is_not_clean(self):
        self.assertFalse(report.is_clean(None))


class ForwardTests(unittest.TestCase):
    def test_the_forward_line_counts_the_faults(self):
        built = report.build(detection([fault("a"), fault("b")]))
        self.assertIn("2", built["forward_line"])

    def test_the_forward_line_counts_the_known_places(self):
        built = report.build(detection([fault("a")]), location([place("a", "/x")]))
        self.assertIn("1 مكانهم معروف", built["forward_line"])

    def test_the_forward_line_counts_the_unknowns(self):
        built = report.build(detection([], ["أ"]))
        self.assertIn("1 حاجة مش معروفة", built["forward_line"])


class MarkdownTests(unittest.TestCase):
    def test_the_markdown_has_a_heading(self):
        self.assertTrue(report.to_markdown(report.build(detection())).startswith("# "))

    def test_the_markdown_names_the_component(self):
        built = report.build(detection([fault("engine.service")]), location([place("engine.service", "/x")]))
        self.assertIn("engine.service", report.to_markdown(built))

    def test_the_markdown_keeps_the_owner_line(self):
        self.assertIn(report.NEEDS_OWNER, report.to_markdown(report.build(detection([fault("a")]))))


class SafetyTests(unittest.TestCase):
    def test_a_non_dict_detection_is_refused(self):
        with self.assertRaises(ValueError):
            report.build("fault")

    def test_the_module_runs_nothing(self):
        source = (LIB / "fault_report.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart"):
            self.assertNotIn(name, source)

    def test_the_report_is_pure(self):
        first = report.build(detection([fault("a")]), location([place("a", "/x")]), causes([cause("a")]))
        second = report.build(detection([fault("a")]), location([place("a", "/x")]), causes([cause("a")]))
        self.assertEqual(first["text"], second["text"])

    def test_the_inputs_are_not_changed(self):
        given = detection([fault("a")])
        before = repr(given)
        report.build(given)
        self.assertEqual(repr(given), before)


if __name__ == "__main__":
    unittest.main()
