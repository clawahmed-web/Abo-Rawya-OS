"""A repair log that cannot be quietly edited: one line, one fingerprint."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repair_ledger as ledger


def entry(when="2026-12-31T10:00", action="restart_service", verdict="allowed", **extra):
    body = {"when": when, "action": action, "verdict": verdict}
    body.update(extra)
    return body


def three_lines():
    log = ledger.new_ledger()
    log = ledger.append(log, entry(when="t1"))
    log = ledger.append(log, entry(when="t2", verdict="refused"))
    log = ledger.append(log, entry(when="t3", verdict="done"))
    return log


class EmptyTests(unittest.TestCase):
    def test_a_new_ledger_is_empty(self):
        self.assertEqual(ledger.new_ledger()["entries"], [])

    def test_a_new_ledger_starts_at_genesis(self):
        self.assertEqual(ledger.new_ledger()["head"], ledger.GENESIS)

    def test_an_empty_chain_is_intact(self):
        self.assertTrue(ledger.verify(ledger.new_ledger())["ok"])

    def test_an_empty_ledger_has_no_last_line(self):
        self.assertIsNone(ledger.last(ledger.new_ledger()))

    def test_an_empty_ledger_counts_zero(self):
        self.assertEqual(ledger.count(ledger.new_ledger()), 0)


class AppendTests(unittest.TestCase):
    def test_an_entry_is_added(self):
        self.assertEqual(ledger.count(ledger.append(ledger.new_ledger(), entry())), 1)

    def test_the_head_moves_to_the_new_digest(self):
        log = ledger.append(ledger.new_ledger(), entry())
        self.assertEqual(log["head"], log["entries"][0]["digest"])

    def test_the_first_line_points_at_genesis(self):
        log = ledger.append(ledger.new_ledger(), entry())
        self.assertEqual(log["entries"][0]["previous"], ledger.GENESIS)

    def test_the_second_line_points_at_the_first(self):
        log = ledger.append(ledger.append(ledger.new_ledger(), entry(when="t1")), entry(when="t2"))
        self.assertEqual(log["entries"][1]["previous"], log["entries"][0]["digest"])

    def test_the_input_ledger_is_not_changed(self):
        first = ledger.new_ledger()
        ledger.append(first, entry())
        self.assertEqual(first["entries"], [])

    def test_a_missing_time_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.append(ledger.new_ledger(), {"action": "restart_service", "verdict": "done"})

    def test_a_missing_action_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.append(ledger.new_ledger(), {"when": "t1", "verdict": "done"})

    def test_a_missing_verdict_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.append(ledger.new_ledger(), {"when": "t1", "action": "restart_service"})

    def test_a_non_dict_entry_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.append(ledger.new_ledger(), "t1")

    def test_a_non_dict_ledger_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.append("log", entry())

    def test_extra_detail_is_kept(self):
        log = ledger.append(ledger.new_ledger(), entry(detail="الخدمة رجعت"))
        self.assertEqual(log["entries"][0]["detail"], "الخدمة رجعت")


class VerifyTests(unittest.TestCase):
    def test_three_lines_are_intact(self):
        self.assertTrue(ledger.verify(three_lines())["ok"])

    def test_the_line_count_is_reported(self):
        self.assertIn("3", ledger.verify(three_lines())["reason"])

    def test_a_changed_verdict_breaks_the_chain(self):
        log = three_lines()
        log["entries"][1]["verdict"] = "allowed"
        self.assertFalse(ledger.verify(log)["ok"])

    def test_a_changed_verdict_breaks_at_that_line(self):
        log = three_lines()
        log["entries"][1]["verdict"] = "allowed"
        self.assertEqual(ledger.verify(log)["broken_at"], 2)

    def test_a_changed_time_breaks_the_chain(self):
        log = three_lines()
        log["entries"][0]["when"] = "t9"
        self.assertFalse(ledger.verify(log)["ok"])

    def test_a_removed_line_breaks_the_chain(self):
        log = three_lines()
        del log["entries"][1]
        self.assertFalse(ledger.verify(log)["ok"])

    def test_a_removed_line_breaks_at_the_next_line(self):
        log = three_lines()
        del log["entries"][1]
        self.assertEqual(ledger.verify(log)["broken_at"], 2)

    def test_a_reordered_pair_breaks_the_chain(self):
        log = three_lines()
        log["entries"][0], log["entries"][1] = log["entries"][1], log["entries"][0]
        self.assertFalse(ledger.verify(log)["ok"])

    def test_a_changed_previous_pointer_breaks_the_chain(self):
        log = three_lines()
        log["entries"][2]["previous"] = ledger.GENESIS
        self.assertFalse(ledger.verify(log)["ok"])

    def test_the_reason_says_where_it_broke(self):
        log = three_lines()
        log["entries"][2]["verdict"] = "x"
        self.assertIn("3", ledger.verify(log)["reason"])

    def test_a_non_dict_ledger_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.verify([])


class TextTests(unittest.TestCase):
    def test_the_dump_has_one_line_per_entry(self):
        self.assertEqual(len(ledger.dump(three_lines()).splitlines()), 3)

    def test_a_dumped_log_loads_back(self):
        text = ledger.dump(three_lines())
        self.assertTrue(ledger.verify(ledger.load(text))["ok"])

    def test_the_loaded_head_matches(self):
        original = three_lines()
        self.assertEqual(ledger.load(ledger.dump(original))["head"], original["head"])

    def test_a_malformed_line_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.load('{"when":"t1"}\nnot json')

    def test_the_malformed_line_number_is_named(self):
        try:
            ledger.load('{"when":"t1"}\nnot json')
        except ValueError as error:
            self.assertIn("2", str(error))

    def test_blank_lines_are_skipped(self):
        self.assertEqual(ledger.count(ledger.load("\n\n")), 0)

    def test_an_edited_line_fails_verification_after_a_round_trip(self):
        text = ledger.dump(three_lines()).replace("refused", "allowed")
        self.assertFalse(ledger.verify(ledger.load(text))["ok"])

    def test_text_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.load(5)


class LastTests(unittest.TestCase):
    def test_the_last_line_is_the_newest(self):
        self.assertEqual(ledger.last(three_lines())["when"], "t3")

    def test_the_last_line_is_a_copy(self):
        log = three_lines()
        ledger.last(log)["verdict"] = "معدّل"
        self.assertEqual(log["entries"][-1]["verdict"], "done")

    def test_last_refuses_junk(self):
        with self.assertRaises(ValueError):
            ledger.last(None)

    def test_count_refuses_junk(self):
        with self.assertRaises(ValueError):
            ledger.count(None)


class SafetyTests(unittest.TestCase):
    def test_the_module_writes_no_file(self):
        source = (LIB / "repair_ledger.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart", "apt-get"):
            self.assertNotIn(name, source)

    def test_the_fingerprint_depends_on_the_line_before(self):
        one = ledger.fingerprint(ledger.GENESIS, entry())
        two = ledger.fingerprint("a" * 64, entry())
        self.assertNotEqual(one, two)

    def test_the_fingerprint_is_a_sha256_hex(self):
        value = ledger.fingerprint(ledger.GENESIS, entry())
        self.assertEqual(len(value), 64)
        self.assertTrue(all(character in "0123456789abcdef" for character in value))

    def test_appending_twice_is_deterministic(self):
        first = ledger.append(ledger.new_ledger(), entry())
        second = ledger.append(ledger.new_ledger(), entry())
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
