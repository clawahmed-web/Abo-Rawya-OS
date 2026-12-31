"""The maintenance report the owner reads and forwards."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import maintenance_report as report


def detection(faults=(), gaps=(), line="فيه عطل."):
    return {"verdict": "fault" if faults else "quiet", "faults": list(faults),
            "noise": [], "gaps": list(gaps), "line": line}


def fault(component="engine.service"):
    return {"kind": "fault", "component": component, "reason": "الخدمة {} فاشلة.".format(component)}


def location(locations=(), unread=(), unplaced=()):
    return {"locations": list(locations), "placed": [], "unplaced": list(unplaced), "unread": list(unread)}


def place(component="engine.service", where="/etc/x"):
    return {"kind": "service", "component": component, "where": where, "located": True}


def causes(entries=(), unnamed=()):
    return {"causes": list(entries), "named": [], "unnamed": list(unnamed)}


def cause(component="engine.service"):
    return {"component": component, "cause": "المساحة خلصت.", "confidence": "high", "label": "عالي"}


def ledger(entries=()):
    return {"head": "x", "entries": list(entries)}


def entry(action="restart_service", verdict="done"):
    return {"action": action, "verdict": verdict, "digest": "d"}


class ShapeTests(unittest.TestCase):
    def test_the_page_has_a_title(self):
        self.assertEqual(report.build(detection())["title"], report.TITLE)

    def test_the_page_has_sections(self):
        self.assertTrue(report.build(detection())["sections"])

    def test_the_sections_are_named(self):
        headings = [section["heading"] for section in report.build(detection())["sections"]]
        self.assertEqual(headings, [report.SECTION_STATE, report.SECTION_FAULTS, report.SECTION_REPAIRS,
                                    report.SECTION_UPDATE, report.SECTION_UNKNOWN, report.SECTION_OWNER])

    def test_every_section_has_at_least_one_line(self):
        for section in report.build(detection())["sections"]:
            self.assertTrue(section["lines"])

    def test_no_detection_is_refused(self):
        with self.assertRaises(ValueError):
            report.build(None)

    def test_the_time_is_printed_when_given(self):
        self.assertIn("١٤:٠٠", report.build(detection(), when="١٤:٠٠")["text"])

    def test_the_text_starts_with_the_title(self):
        self.assertTrue(report.build(detection())["text"].startswith(report.TITLE))


class FaultSectionTests(unittest.TestCase):
    def build(self):
        return report.build(detection([fault()]), location([place()]), causes([cause()]))

    def test_the_fault_is_named(self):
        self.assertIn("engine.service", self.build()["text"])

    def test_the_place_is_in_the_page(self):
        self.assertIn("/etc/x", self.build()["text"])

    def test_the_cause_is_in_the_page(self):
        self.assertIn("المساحة خلصت", self.build()["text"])

    def test_the_confidence_is_in_the_page(self):
        self.assertIn("عالي", self.build()["text"])

    def test_a_missing_place_says_unknown(self):
        built = report.build(detection([fault()]), location([], unplaced=[{"component": "ghost"}]))
        self.assertIn("مش معروف", built["text"])

    def test_a_quiet_machine_says_no_fault(self):
        self.assertIn(report.NO_FAULT, report.build(detection())["text"])

    def test_the_headline_counts_the_faults(self):
        self.assertIn("1", self.build()["headline"])


class RepairSectionTests(unittest.TestCase):
    def test_no_ledger_says_no_repairs(self):
        self.assertIn(report.NO_REPAIRS, report.build(detection())["text"])

    def test_an_empty_ledger_says_no_repairs(self):
        self.assertIn(report.NO_REPAIRS, report.build(detection(), ledger=ledger())["text"])

    def test_the_attempt_count_is_shown(self):
        built = report.build(detection(), ledger=ledger([entry(), entry()]))
        self.assertIn("2", built["text"])

    def test_the_last_entry_is_shown(self):
        built = report.build(detection(), ledger=ledger([entry(action="repair_package", verdict="failed")]))
        self.assertIn("repair_package", built["text"])

    def test_a_stopped_loop_is_stated(self):
        built = report.build(detection(), attempts={"stopped": True, "stopped_on": "restart_service"})
        self.assertIn("واقفة", built["text"])

    def test_the_repair_count_is_in_the_counts(self):
        built = report.build(detection(), ledger=ledger([entry()]))
        self.assertEqual(built["counts"]["repairs"], 1)


class UpdateSectionTests(unittest.TestCase):
    def test_no_update_says_so(self):
        self.assertIn(report.NO_UPDATE, report.build(detection())["text"])

    def test_an_update_line_is_shown(self):
        built = report.build(detection(), update={"line": "خطة تحديث ذاتي جاهزة من 1.3 لـ1.4."})
        self.assertIn("1.4", built["text"])

    def test_an_update_makes_the_owner_section_active(self):
        self.assertTrue(report.build(detection(), update={"line": "خطة"})["needs_owner"])


class UnknownTests(unittest.TestCase):
    def test_a_gap_is_listed(self):
        built = report.build(detection([], gaps=["الأقراص مش مقروءة"]))
        self.assertIn("الأقراص مش مقروءة", built["text"])

    def test_an_unread_source_is_listed(self):
        built = report.build(detection(), location(unread=["الخدمات مش مقروءة"]))
        self.assertIn("الخدمات مش مقروءة", built["text"])

    def test_an_unnamed_cause_is_listed(self):
        built = report.build(detection(), None, causes([], unnamed=[{"component": "ghost"}]))
        self.assertIn("سبب مش معروف", built["text"])

    def test_no_gap_says_nothing_known(self):
        self.assertIn(report.NOTHING_UNKNOWN, report.build(detection())["text"])

    def test_the_unknown_count_is_reported(self):
        built = report.build(detection([], gaps=["أ", "ب"]))
        self.assertEqual(built["counts"]["unknown"], 2)


class OwnerTests(unittest.TestCase):
    def test_a_fault_needs_the_owner(self):
        self.assertTrue(report.build(detection([fault()]))["needs_owner"])

    def test_a_clean_machine_needs_nothing(self):
        self.assertFalse(report.build(detection())["needs_owner"])

    def test_the_owner_line_says_the_word_is_his(self):
        self.assertIn("كلمتك", report.build(detection([fault()]))["text"])

    def test_a_clean_machine_says_nothing_is_needed(self):
        self.assertIn(report.NOTHING_FOR_OWNER, report.build(detection())["text"])

    def test_the_report_never_claims_a_repair_happened(self):
        self.assertNotIn("اتصلح", report.build(detection([fault()]), ledger=ledger([entry()]))["text"])


class SecretTests(unittest.TestCase):
    def test_a_secret_in_a_cause_is_dropped(self):
        built = report.build(detection([fault()]), None, causes([{"component": "engine.service",
                                                                  "cause": "token=abc", "label": "عالي"}]))
        self.assertNotIn("token=abc", built["text"])

    def test_a_clean_report_passes_the_clean_check(self):
        self.assertTrue(report.is_clean(report.build(detection([fault()]))))

    def test_junk_is_not_clean(self):
        self.assertFalse(report.is_clean(None))


class OutputTests(unittest.TestCase):
    def test_the_markdown_has_a_heading(self):
        self.assertTrue(report.build(detection())["markdown"].startswith("# "))

    def test_the_markdown_keeps_the_sections(self):
        self.assertIn(report.SECTION_OWNER, report.build(detection())["markdown"])

    def test_the_forward_line_counts_the_faults(self):
        self.assertIn("1", report.build(detection([fault()]))["forward_line"])

    def test_a_clean_forward_line_says_no_fault(self):
        self.assertIn("مفيش عطل", report.build(detection())["forward_line"])

    def test_a_gap_only_forward_line_mentions_the_unknown(self):
        self.assertIn("مش معروفة", report.build(detection([], gaps=["أ"]))["forward_line"])

    def test_describe_returns_the_headline(self):
        self.assertTrue(report.describe(report.build(detection())))

    def test_describe_refuses_junk(self):
        with self.assertRaises(ValueError):
            report.describe(None)


class SafetyTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "maintenance_report.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        first = report.build(detection([fault()]))
        second = report.build(detection([fault()]))
        self.assertEqual(first["text"], second["text"])

    def test_the_input_is_not_changed(self):
        given = detection([fault()])
        before = repr(given)
        report.build(given)
        self.assertEqual(repr(given), before)


if __name__ == "__main__":
    unittest.main()
