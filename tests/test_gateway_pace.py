"""The gateway asks the pacer before it sends, and tells it what the call cost."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import call_pace as pace
import engine_gateway as gateway


URL = "https://gateway.example"
KEY = "k-123"
NOW = 1700000000
MESSAGES = [{"role": "user", "content": "اسأل حاجة"}]


def answer(neurons=9.32):
    return 200, {"response": "تمام", "model": "m", "ms": 100, "usage": {"neurons": neurons}}


class Desk(object):
    """A ledger and a clock, wired the way the desktop will wire them."""

    def __init__(self, now=NOW):
        self.now = now
        self.calls = []
        self.sent = 0
        self.status = 200

    def gate(self, kind):
        return pace.pace(self.calls, self.now, kind)

    def record(self, neurons, kind):
        self.calls.append({"ts": self.now, "neurons": neurons, "kind": kind})

    def post(self, url, headers, body):
        self.sent += 1
        return answer()

    def gateway(self, limit=gateway.DAILY_NEURONS):
        return gateway.Gateway(URL, KEY, self.post, limit=limit,
                               gate=self.gate, record=self.record)


class AllowedTests(unittest.TestCase):
    def test_the_first_call_goes(self):
        desk = Desk()
        self.assertTrue(desk.gateway().ask("m", MESSAGES)["ok"])

    def test_the_first_call_reaches_the_network(self):
        desk = Desk()
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.sent, 1)

    def test_a_sent_call_is_written_down(self):
        desk = Desk()
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(len(desk.calls), 1)

    def test_the_written_call_carries_what_it_cost(self):
        desk = Desk()
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.calls[0]["neurons"], 9.32)

    def test_the_written_call_carries_its_kind(self):
        desk = Desk()
        desk.gateway().ask("m", MESSAGES, "benchmark")
        self.assertEqual(desk.calls[0]["kind"], "benchmark")

    def test_a_chat_call_is_the_default_kind(self):
        desk = Desk()
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.calls[0]["kind"], pace.CHAT)

    def test_the_answer_still_carries_the_text(self):
        desk = Desk()
        self.assertEqual(desk.gateway().ask("m", MESSAGES)["response"], "تمام")


class GatedTests(unittest.TestCase):
    def test_a_second_call_right_away_does_not_reach_the_network(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        engine.ask("m", MESSAGES)
        self.assertEqual(desk.sent, 1)

    def test_the_gated_answer_is_not_ok(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        self.assertFalse(engine.ask("m", MESSAGES)["ok"])

    def test_the_gated_answer_says_it_was_the_gate(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        self.assertTrue(engine.ask("m", MESSAGES)["gated"])

    def test_the_gated_answer_says_how_long_to_wait(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        self.assertEqual(engine.ask("m", MESSAGES)["wait_s"], pace.MIN_GAP_S)

    def test_the_gated_answer_carries_a_reason(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        self.assertTrue(engine.ask("m", MESSAGES)["reason"])

    def test_a_call_after_the_gap_goes_again(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        desk.now += pace.MIN_GAP_S
        self.assertTrue(engine.ask("m", MESSAGES)["ok"])

    def test_the_benchmark_cap_stops_the_benchmark(self):
        desk = Desk()
        desk.calls.append({"ts": NOW - 600, "neurons": 5000, "kind": pace.BENCHMARK})
        self.assertFalse(desk.gateway().ask("m", MESSAGES, "benchmark")["ok"])

    def test_the_benchmark_cap_does_not_stop_the_chat(self):
        desk = Desk()
        desk.calls.append({"ts": NOW - 600, "neurons": 5000, "kind": pace.BENCHMARK})
        self.assertTrue(desk.gateway().ask("m", MESSAGES, "chat")["ok"])

    def test_the_daily_ceiling_stops_everything(self):
        desk = Desk()
        desk.calls.append({"ts": NOW - 600, "neurons": 10000, "kind": pace.CHAT})
        self.assertFalse(desk.gateway().ask("m", MESSAGES)["ok"])

    def test_a_gated_call_costs_nothing(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        before = engine.used
        engine.ask("m", MESSAGES)
        self.assertEqual(engine.used, before)

    def test_a_gated_call_is_not_written_down(self):
        desk = Desk()
        engine = desk.gateway()
        engine.ask("m", MESSAGES)
        engine.ask("m", MESSAGES)
        self.assertEqual(len(desk.calls), 1)


class NotRecordedTests(unittest.TestCase):
    def desk_with(self, status, body=None):
        desk = Desk()

        def post(url, headers, body_):
            desk.sent += 1
            return status, (body if body is not None else {})
        desk.post = post
        return desk

    def test_a_refused_key_is_not_written_down(self):
        desk = self.desk_with(401)
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.calls, [])

    def test_a_refused_key_is_reported(self):
        desk = self.desk_with(401)
        self.assertEqual(desk.gateway().ask("m", MESSAGES)["reason"], gateway.NO_KEY)

    def test_too_many_requests_is_not_written_down(self):
        desk = self.desk_with(429, {"retry_after_s": 12})
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.calls, [])

    def test_too_many_requests_passes_the_wait(self):
        desk = self.desk_with(429, {"retry_after_s": 12})
        self.assertEqual(desk.gateway().ask("m", MESSAGES)["retry_after_s"], 12)

    def test_a_withdrawn_model_is_not_written_down(self):
        desk = self.desk_with(410, {"error": "deprecated model"})
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.calls, [])

    def test_a_broken_connection_is_not_written_down(self):
        desk = Desk()

        def post(url, headers, body):
            raise OSError("no route")
        desk.post = post
        desk.gateway().ask("m", MESSAGES)
        self.assertEqual(desk.calls, [])

    def test_the_gateway_budget_still_stops_before_the_gate(self):
        desk = Desk()
        engine = desk.gateway(limit=5)
        engine.spent(5)
        self.assertEqual(engine.ask("m", MESSAGES)["reason"], gateway.NO_BUDGET)

    def test_a_stopped_gateway_does_not_reach_the_network(self):
        desk = Desk()
        engine = desk.gateway(limit=5)
        engine.spent(5)
        engine.ask("m", MESSAGES)
        self.assertEqual(desk.sent, 0)


class ValidationTests(unittest.TestCase):
    def test_a_gate_that_is_not_a_function_is_refused(self):
        with self.assertRaises(ValueError):
            gateway.Gateway(URL, KEY, lambda u, h, b: answer(), gate="yes")

    def test_a_recorder_that_is_not_a_function_is_refused(self):
        with self.assertRaises(ValueError):
            gateway.Gateway(URL, KEY, lambda u, h, b: answer(), record=5)

    def test_a_gate_that_answers_with_something_else_is_refused(self):
        desk = Desk()
        engine = gateway.Gateway(URL, KEY, desk.post, gate=lambda kind: "yes")
        with self.assertRaises(ValueError):
            engine.ask("m", MESSAGES)

    def test_an_empty_kind_is_refused(self):
        desk = Desk()
        with self.assertRaises(ValueError):
            desk.gateway().ask("m", MESSAGES, "  ")

    def test_a_kind_that_is_not_text_is_refused(self):
        desk = Desk()
        with self.assertRaises(ValueError):
            desk.gateway().ask("m", MESSAGES, 3)

    def test_a_gateway_without_a_gate_still_works(self):
        engine = gateway.Gateway(URL, KEY, lambda u, h, b: answer())
        self.assertTrue(engine.ask("m", MESSAGES)["ok"])


if __name__ == "__main__":
    unittest.main()
