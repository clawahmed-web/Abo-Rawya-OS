"""The ledger keeps the calls on the disk and answers the gateway from them."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import call_pace as pace
import pace_ledger as ledger


DAY = 1700000000 - (1700000000 % 86400)
NOW = DAY + 3600


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="rawya-pace-")
        self.path = os.path.join(self.folder.name, "calls.jsonl")
        self.ledger = ledger.Ledger(self.path)

    def tearDown(self):
        self.folder.cleanup()

    def write_lines(self, *lines):
        with open(self.path, "w", encoding="utf-8") as handle:
            for line in lines:
                handle.write(line + "\n")


class PathTests(unittest.TestCase):
    def test_a_path_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.Ledger(3)

    def test_an_empty_path_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.Ledger("  ")

    def test_a_missing_folder_is_refused(self):
        with self.assertRaises(ValueError):
            ledger.Ledger("/no-such-folder-rawya/calls.jsonl")

    def test_the_path_is_kept(self):
        self.assertTrue(ledger.Ledger("/tmp/calls.jsonl").path.endswith("calls.jsonl"))

    def test_the_ledger_names_its_file_in_a_repr(self):
        self.assertIn("calls.jsonl", repr(ledger.Ledger("/tmp/calls.jsonl")))


class EmptyTests(Base):
    def test_a_file_that_does_not_exist_has_no_calls(self):
        self.assertEqual(self.ledger.calls(), [])

    def test_a_file_that_does_not_exist_has_nothing_broken(self):
        self.assertEqual(self.ledger.read()["broken"], 0)

    def test_a_file_that_does_not_exist_is_not_created_by_reading(self):
        self.ledger.calls()
        self.assertFalse(os.path.exists(self.path))

    def test_an_empty_file_has_no_calls(self):
        self.write_lines()
        self.assertEqual(self.ledger.calls(), [])

    def test_the_first_call_of_the_day_goes(self):
        self.assertTrue(self.ledger.gate(now=NOW)["allowed"])

    def test_an_empty_ledger_has_the_whole_day(self):
        self.assertEqual(self.ledger.remaining(now=NOW)["neurons_left"], pace.DAY_NEURONS)


class RecordTests(Base):
    def test_a_written_call_is_read_back(self):
        self.ledger.record(9.32, now=NOW)
        self.assertEqual(len(self.ledger.calls()), 1)

    def test_a_written_call_keeps_its_neurons(self):
        self.ledger.record(9.32, now=NOW)
        self.assertEqual(self.ledger.calls()[0]["neurons"], 9.32)

    def test_a_written_call_keeps_its_time(self):
        self.ledger.record(9.32, now=NOW)
        self.assertEqual(self.ledger.calls()[0]["ts"], NOW)

    def test_a_written_call_keeps_its_kind(self):
        self.ledger.record(9.32, pace.BENCHMARK, now=NOW)
        self.assertEqual(self.ledger.calls()[0]["kind"], pace.BENCHMARK)

    def test_a_call_is_a_chat_unless_it_says_otherwise(self):
        self.ledger.record(1, now=NOW)
        self.assertEqual(self.ledger.calls()[0]["kind"], pace.CHAT)

    def test_the_record_comes_back_as_written(self):
        item = self.ledger.record(4, now=NOW)
        self.assertEqual(item, {"ts": NOW, "neurons": 4.0, "kind": pace.CHAT})

    def test_a_second_ledger_on_the_same_file_sees_the_first_call(self):
        self.ledger.record(4, now=NOW)
        self.assertEqual(len(ledger.Ledger(self.path).calls()), 1)

    def test_a_call_after_another_waits(self):
        self.ledger.record(4, now=NOW)
        self.assertEqual(self.ledger.gate(now=NOW)["state"], pace.WAIT)

    def test_a_call_after_the_gap_goes(self):
        self.ledger.record(4, now=NOW)
        self.assertTrue(self.ledger.gate(now=NOW + pace.MIN_GAP_S)["allowed"])

    def test_the_spent_neurons_show_in_the_remaining(self):
        self.ledger.record(100, now=NOW)
        self.assertEqual(self.ledger.remaining(now=NOW)["neurons_left"], pace.DAY_NEURONS - 100)

    def test_a_benchmark_call_does_not_eat_the_chat_share(self):
        self.ledger.record(100, pace.BENCHMARK, now=NOW)
        self.assertEqual(self.ledger.remaining(now=NOW)["benchmark_left"], pace.BENCHMARK_NEURONS - 100)

    def test_a_negative_neuron_count_is_refused(self):
        with self.assertRaises(ValueError):
            self.ledger.record(-1, now=NOW)

    def test_a_true_neuron_count_is_refused(self):
        with self.assertRaises(ValueError):
            self.ledger.record(True, now=NOW)

    def test_neurons_that_are_not_a_number_are_refused(self):
        with self.assertRaises(ValueError):
            self.ledger.record("9", now=NOW)

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            self.ledger.record(4, "video", now=NOW)

    def test_a_negative_moment_is_refused(self):
        with self.assertRaises(ValueError):
            self.ledger.record(4, now=-1)

    def test_a_refused_call_writes_nothing(self):
        with self.assertRaises(ValueError):
            self.ledger.record(-1, now=NOW)
        self.assertFalse(os.path.exists(self.path))

    def test_a_call_written_now_uses_the_clock(self):
        before = int(__import__("time").time())
        item = self.ledger.record(1)
        self.assertGreaterEqual(item["ts"], before)


class BrokenLineTests(Base):
    def test_a_line_that_is_not_json_is_counted(self):
        self.write_lines("not json")
        self.assertEqual(self.ledger.read()["broken"], 1)

    def test_a_line_that_is_not_json_is_skipped(self):
        self.write_lines("not json")
        self.assertEqual(self.ledger.calls(), [])

    def test_a_line_without_a_time_is_counted(self):
        self.write_lines(json.dumps({"neurons": 4, "kind": "chat"}))
        self.assertEqual(self.ledger.read()["broken"], 1)

    def test_a_line_without_neurons_is_counted(self):
        self.write_lines(json.dumps({"ts": NOW, "kind": "chat"}))
        self.assertEqual(self.ledger.read()["broken"], 1)

    def test_a_line_with_an_unknown_kind_is_counted(self):
        self.write_lines(json.dumps({"ts": NOW, "neurons": 4, "kind": "video"}))
        self.assertEqual(self.ledger.read()["broken"], 1)

    def test_a_line_that_is_a_list_is_counted(self):
        self.write_lines(json.dumps([NOW, 4]))
        self.assertEqual(self.ledger.read()["broken"], 1)

    def test_a_blank_line_is_not_broken(self):
        self.write_lines("")
        self.assertEqual(self.ledger.read()["broken"], 0)

    def test_the_good_lines_survive_a_broken_one(self):
        self.write_lines(json.dumps({"ts": NOW - 600, "neurons": 4, "kind": "chat"}), "not json")
        self.assertEqual(len(self.ledger.calls()), 1)

    def test_a_broken_line_does_not_stop_the_gate(self):
        self.write_lines("not json")
        self.assertTrue(self.ledger.gate(now=NOW)["allowed"])


class GateTests(Base):
    def test_the_daily_ceiling_stops_the_day(self):
        self.ledger.record(10000, now=NOW - 600)
        self.assertEqual(self.ledger.gate(now=NOW)["state"], pace.REFUSED)

    def test_the_benchmark_cap_stops_the_benchmark(self):
        self.ledger.record(5000, pace.BENCHMARK, now=NOW - 600)
        self.assertEqual(self.ledger.gate(pace.BENCHMARK, now=NOW)["state"], pace.REFUSED)

    def test_the_benchmark_cap_leaves_the_chat_alone(self):
        self.ledger.record(5000, pace.BENCHMARK, now=NOW - 600)
        self.assertTrue(self.ledger.gate(pace.CHAT, now=NOW)["allowed"])

    def test_the_gate_refuses_an_unknown_kind(self):
        with self.assertRaises(ValueError):
            self.ledger.gate("video", now=NOW)

    def test_yesterdays_calls_do_not_count_today(self):
        self.ledger.record(9000, now=DAY - 60)
        self.assertEqual(self.ledger.remaining(now=NOW)["neurons_left"], pace.DAY_NEURONS)

    def test_today_lists_only_the_calls_of_the_day(self):
        self.ledger.record(1, now=DAY - 60)
        self.ledger.record(1, now=NOW - 10)
        self.assertEqual(len(self.ledger.today(now=NOW)), 1)


if __name__ == "__main__":
    unittest.main()
