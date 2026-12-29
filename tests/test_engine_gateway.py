"""The gateway client: one question, one answer, a hard stop at the allowance."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import engine_gateway

URL = "https://aburawy-ai-gateway.clawahmed.workers.dev"
MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"


def ask_text(text="hi"):
    return [{"role": "user", "content": text}]


class Recorder(object):
    def __init__(self, status=200, body=None, problem=None):
        self.calls = []
        self.status = status
        self.body = body if body is not None else {
            "model": MODEL,
            "response": "أهلاً",
            "ms": 12,
            "usage": {"neurons": 9.5},
        }
        self.problem = problem

    def __call__(self, url, headers, body):
        self.calls.append({"url": url, "headers": headers, "body": body})
        if self.problem:
            raise self.problem
        return self.status, self.body


def gateway(post=None, limit=engine_gateway.DAILY_NEURONS):
    return engine_gateway.Gateway(URL, "test-key", post or Recorder(), limit=limit)


class AnswerTests(unittest.TestCase):
    def test_a_good_answer_comes_back(self):
        report = gateway().ask(MODEL, ask_text())
        self.assertTrue(report["ok"])
        self.assertEqual(report["response"], "أهلاً")

    def test_the_call_goes_to_the_chat_endpoint(self):
        post = Recorder()
        gateway(post).ask(MODEL, ask_text())
        self.assertEqual(post.calls[0]["url"], URL + "/v1/chat")

    def test_the_key_goes_in_the_header(self):
        post = Recorder()
        gateway(post).ask(MODEL, ask_text())
        self.assertEqual(post.calls[0]["headers"]["X-Gateway-Key"], "test-key")

    def test_the_model_and_messages_are_sent(self):
        post = Recorder()
        gateway(post).ask(MODEL, ask_text("سؤال"))
        self.assertEqual(post.calls[0]["body"]["model"], MODEL)
        self.assertEqual(post.calls[0]["body"]["messages"][0]["content"], "سؤال")

    def test_the_answer_carries_what_it_cost(self):
        report = gateway().ask(MODEL, ask_text())
        self.assertEqual(report["neurons"], 9.5)
        self.assertAlmostEqual(report["remaining"], engine_gateway.DAILY_NEURONS - 9.5)

    def test_an_answer_without_usage_costs_nothing_on_the_books(self):
        post = Recorder(body={"response": "ok"})
        report = gateway(post).ask(MODEL, ask_text())
        self.assertEqual(report["neurons"], 0.0)


class RefusalTests(unittest.TestCase):
    def test_a_refused_key_is_reported(self):
        report = gateway(Recorder(status=401, body={"error": "unauthorized"})).ask(MODEL, ask_text())
        self.assertFalse(report["ok"])
        self.assertEqual(report["reason"], engine_gateway.NO_KEY)

    def test_a_refused_key_costs_nothing(self):
        client = gateway(Recorder(status=401, body={"error": "unauthorized"}))
        client.ask(MODEL, ask_text())
        self.assertEqual(client.used, 0.0)

    def test_too_many_requests_is_reported_with_the_wait(self):
        post = Recorder(status=429, body={"error": "rate limited", "retry_after_s": 45})
        report = gateway(post).ask(MODEL, ask_text())
        self.assertEqual(report["reason"], engine_gateway.TOO_FAST)
        self.assertEqual(report["retry_after_s"], 45)

    def test_a_withdrawn_model_is_reported_as_withdrawn(self):
        post = Recorder(status=502, body={"error": "5028: @cf/meta/old was deprecated on 2026-11-20"})
        report = gateway(post).ask(MODEL, ask_text())
        self.assertEqual(report["reason"], engine_gateway.DEPRECATED)

    def test_another_error_is_reported_with_its_status(self):
        report = gateway(Recorder(status=500, body={"error": "boom"})).ask(MODEL, ask_text())
        self.assertFalse(report["ok"])
        self.assertIn("500", report["reason"])

    def test_an_unreachable_gateway_is_reported(self):
        report = gateway(Recorder(problem=OSError("no route"))).ask(MODEL, ask_text())
        self.assertEqual(report["reason"], engine_gateway.UNREACHABLE)

    def test_a_refusal_is_not_retried(self):
        post = Recorder(status=401, body={"error": "unauthorized"})
        gateway(post).ask(MODEL, ask_text())
        self.assertEqual(len(post.calls), 1)


class BudgetTests(unittest.TestCase):
    def test_the_day_stops_at_the_allowance(self):
        client = gateway(Recorder(), limit=9)
        client.ask(MODEL, ask_text())
        report = client.ask(MODEL, ask_text())
        self.assertEqual(report["reason"], engine_gateway.NO_BUDGET)

    def test_a_stopped_day_sends_nothing(self):
        post = Recorder()
        client = gateway(post, limit=9)
        client.ask(MODEL, ask_text())
        client.ask(MODEL, ask_text())
        self.assertEqual(len(post.calls), 1)

    def test_spending_is_added_up(self):
        client = gateway(limit=100)
        client.ask(MODEL, ask_text())
        client.ask(MODEL, ask_text())
        self.assertAlmostEqual(client.used, 19.0)

    def test_remaining_never_goes_negative(self):
        client = gateway(limit=5)
        client.ask(MODEL, ask_text())
        self.assertEqual(client.remaining(), 0.0)

    def test_a_negative_cost_is_refused(self):
        client = gateway()
        with self.assertRaises(ValueError):
            client.spent(-1)


class ShapeTests(unittest.TestCase):
    def test_a_gateway_needs_https(self):
        with self.assertRaises(ValueError):
            engine_gateway.Gateway("http://plain.example", "k", Recorder())

    def test_a_gateway_needs_a_key(self):
        with self.assertRaises(ValueError):
            engine_gateway.Gateway(URL, "  ", Recorder())

    def test_a_gateway_needs_a_post_function(self):
        with self.assertRaises(ValueError):
            engine_gateway.Gateway(URL, "k", None)

    def test_the_allowance_is_a_positive_number(self):
        with self.assertRaises(ValueError):
            engine_gateway.Gateway(URL, "k", Recorder(), limit=0)

    def test_an_empty_message_list_is_refused(self):
        with self.assertRaises(ValueError):
            gateway().ask(MODEL, [])

    def test_an_unknown_role_is_refused(self):
        with self.assertRaises(ValueError):
            gateway().ask(MODEL, [{"role": "robot", "content": "hi"}])

    def test_an_empty_model_is_refused(self):
        with self.assertRaises(ValueError):
            gateway().ask("  ", ask_text())

    def test_the_key_is_not_in_the_representation(self):
        self.assertNotIn("test-key", repr(gateway()))


if __name__ == "__main__":
    unittest.main()
