"""Sending: only with the owner's account, only inside the free allowance."""
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import cloud_engine as engine
import engine_client as client

ACCOUNT = "0123456789abcdef0123456789abcdef"
TOKEN = "token-that-must-never-be-echoed"
ENV = {"CLOUDFLARE_ACCOUNT_ID": ACCOUNT, "CLOUDFLARE_API_TOKEN": TOKEN}
GRANITE = "@cf/ibm-granite/granite-4.0-h-micro"


def messages(text="ازيك يا أبو راوي"):
    return [{"role": "user", "content": text}]


class Recorder(object):
    """A transport that sends nothing and remembers what it was given."""

    def __init__(self, status=200, payload=None):
        self.status = status
        self.payload = payload if payload is not None else {
            "success": True, "result": {"response": " تمام"}}
        self.calls = []

    def __call__(self, url, body, headers):
        self.calls.append({"url": url, "body": body, "headers": headers})
        return self.status, self.payload


class EstimateTests(unittest.TestCase):
    def test_the_estimate_is_generous(self):
        self.assertEqual(client.estimate_tokens(messages("abcdefgh")), 2)

    def test_the_estimate_never_comes_out_zero_for_a_question(self):
        self.assertEqual(client.estimate_tokens(messages("a")), 1)

    def test_an_empty_conversation_costs_nothing_to_estimate(self):
        self.assertEqual(client.estimate_tokens([]), 0)

    def test_messages_without_text_are_refused(self):
        with self.assertRaises(ValueError):
            client.estimate_tokens([{"role": "user"}])


class CredentialGateTests(unittest.TestCase):
    def test_nothing_is_sent_without_the_owners_account(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(), {}, transport=sender)
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "no_credentials")
        self.assertEqual(sender.calls, [])

    def test_the_gate_names_both_missing_pieces(self):
        answer = client.ask(messages(), engine.NeuronBudget(), {})
        self.assertEqual(answer["missing"], ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"])

    def test_the_gate_says_nothing_was_held(self):
        answer = client.ask(messages(), engine.NeuronBudget(), {})
        self.assertIn("مش معايا", answer["message"])

    def test_a_half_account_is_not_enough(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(),
                            {"CLOUDFLARE_ACCOUNT_ID": ACCOUNT}, transport=sender)
        self.assertFalse(answer["ok"])
        self.assertEqual(sender.calls, [])


class SendTests(unittest.TestCase):
    def test_a_good_reply_comes_back_as_text(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(), ENV, transport=sender)
        self.assertTrue(answer["ok"])
        self.assertEqual(answer["text"], "تمام")

    def test_the_call_goes_to_the_account_and_the_model(self):
        sender = Recorder()
        client.ask(messages(), engine.NeuronBudget(), ENV, transport=sender)
        self.assertIn(ACCOUNT, sender.calls[0]["url"])
        self.assertTrue(sender.calls[0]["url"].endswith("/ai/run/" + GRANITE))

    def test_the_body_is_the_conversation_and_the_model(self):
        sender = Recorder()
        client.ask(messages("عايز الجدول"), engine.NeuronBudget(), ENV, transport=sender)
        body = sender.calls[0]["body"]
        self.assertEqual(body["model"], GRANITE)
        self.assertEqual(body["messages"][0]["content"], "عايز الجدول")

    def test_the_token_travels_in_the_header_and_nowhere_else(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(), ENV, transport=sender)
        self.assertEqual(sender.calls[0]["headers"]["Authorization"], "Bearer " + TOKEN)
        self.assertNotIn(TOKEN, json.dumps(answer, ensure_ascii=False))
        self.assertNotIn(TOKEN, json.dumps(sender.calls[0]["body"], ensure_ascii=False))

    def test_a_call_costs_what_the_plan_said(self):
        budget = engine.NeuronBudget()
        answer = client.ask(messages(), budget, ENV, transport=Recorder())
        self.assertEqual(budget.used, answer["spent"])
        self.assertGreater(answer["spent"], 0)

    def test_the_answer_says_what_is_left(self):
        budget = engine.NeuronBudget()
        answer = client.ask(messages(), budget, ENV, transport=Recorder())
        self.assertEqual(answer["remaining"], 10000 - answer["spent"])


class StopTests(unittest.TestCase):
    def test_a_call_over_the_allowance_never_reaches_the_engine(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(used=9999), ENV,
                            transport=sender, input_tokens=1000000)
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "daily_free_limit")
        self.assertEqual(sender.calls, [])

    def test_the_stop_tells_the_owner_and_promises_no_payment(self):
        answer = client.ask(messages(), engine.NeuronBudget(used=9999), ENV,
                            input_tokens=1000000)
        self.assertIn("رصيد المحرك المجاني", answer["message"])
        self.assertIn("مش هعمل أي دفع", answer["message"])

    def test_a_paid_model_never_reaches_the_engine(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(), ENV, transport=sender,
                            model="@cf/moonshotai/kimi-k2.6")
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "refused")
        self.assertEqual(sender.calls, [])

    def test_an_unknown_model_never_reaches_the_engine(self):
        sender = Recorder()
        answer = client.ask(messages(), engine.NeuronBudget(), ENV, transport=sender,
                            model="@cf/nobody/nothing")
        self.assertFalse(answer["ok"])
        self.assertEqual(sender.calls, [])


class FailureTests(unittest.TestCase):
    def test_a_failed_call_costs_nothing(self):
        budget = engine.NeuronBudget()
        answer = client.ask(messages(), budget, ENV,
                            transport=Recorder(400, {"success": False,
                                                     "errors": [{"message": "out of Neurons"}]}))
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["reason"], "engine_error")
        self.assertEqual(budget.used, 0)

    def test_cloudflares_own_reason_is_kept(self):
        answer = client.ask(messages(), engine.NeuronBudget(), ENV,
                            transport=Recorder(429, {"success": False,
                                                     "errors": [{"message": "rate limited"}]}))
        self.assertEqual(answer["message"], "rate limited")

    def test_a_reply_with_no_text_is_a_failure(self):
        answer = client.ask(messages(), engine.NeuronBudget(), ENV,
                            transport=Recorder(200, {"success": True, "result": {}}))
        self.assertFalse(answer["ok"])


class AccountFileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "cloudflare.json")

    def test_a_missing_file_says_the_account_is_missing(self):
        answer = client.config_from_file(os.path.join(self.folder, "nothing.json"))
        self.assertFalse(answer["ready"])
        self.assertEqual(answer["missing"], ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"])

    def test_the_written_file_is_read_back_without_showing_it(self):
        client.write_config(ACCOUNT, TOKEN, self.path)
        answer = client.config_from_file(self.path)
        self.assertTrue(answer["ready"])
        self.assertEqual(answer["env"]["CLOUDFLARE_API_TOKEN"], TOKEN)
        self.assertNotIn(TOKEN, answer["message"])
        self.assertNotIn(TOKEN, answer["path"])

    def test_the_answer_of_a_real_call_carries_no_key(self):
        client.write_config(ACCOUNT, TOKEN, self.path)
        keys = client.config_from_file(self.path)
        answer = client.ask(messages(), engine.NeuronBudget(), keys["env"], transport=Recorder())
        self.assertTrue(answer["ok"])
        self.assertNotIn(TOKEN, json.dumps(answer, ensure_ascii=False))

    def test_the_written_file_is_only_for_the_owner(self):
        client.write_config(ACCOUNT, TOKEN, self.path)
        mode = stat.S_IMODE(os.stat(self.path).st_mode)
        self.assertEqual(mode, 0o600)

    def test_a_broken_file_is_not_mistaken_for_a_ready_one(self):
        Path(self.path).write_text("not json", encoding="utf-8")
        answer = client.config_from_file(self.path)
        self.assertFalse(answer["ready"])

    def test_writing_refuses_an_empty_account(self):
        with self.assertRaises(ValueError):
            client.write_config("", TOKEN, self.path)


class StatusTests(unittest.TestCase):
    def test_status_says_the_engine_cannot_send_yet(self):
        line = client.status(engine.NeuronBudget(), {})
        self.assertFalse(line["can_send"])
        self.assertEqual(line["free_per_day"], 10000)


if __name__ == "__main__":
    unittest.main()
