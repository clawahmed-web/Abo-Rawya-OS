"""The one call the chat panel makes: compose, then ask the gateway."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import chat_send as send


class FakeGateway(object):
    def __init__(self, answer=None):
        self.calls = []
        self.answer = answer or {"ok": True, "response": "تمام", "model": "m1",
                                 "neurons": 9.32, "remaining": 9990}

    def ask(self, model, messages, kind="chat"):
        self.calls.append({"model": model, "messages": messages, "kind": kind})
        return self.answer


class SentTests(unittest.TestCase):
    def test_a_typed_line_is_sent(self):
        gateway = FakeGateway()
        answer = send.send(gateway, "m1", "اسأل عن الطقس")
        self.assertTrue(answer["ok"])
        self.assertTrue(answer["sent"])

    def test_the_gateway_is_called_once(self):
        gateway = FakeGateway()
        send.send(gateway, "m1", "سؤال")
        self.assertEqual(len(gateway.calls), 1)

    def test_the_model_goes_as_given(self):
        gateway = FakeGateway()
        send.send(gateway, "llama-3", "سؤال")
        self.assertEqual(gateway.calls[0]["model"], "llama-3")

    def test_the_call_is_a_chat(self):
        gateway = FakeGateway()
        send.send(gateway, "m1", "سؤال")
        self.assertEqual(gateway.calls[0]["kind"], "chat")

    def test_the_message_is_one_user_turn(self):
        gateway = FakeGateway()
        send.send(gateway, "m1", "سؤال")
        messages = gateway.calls[0]["messages"]
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "user")

    def test_the_answer_carries_the_text(self):
        self.assertEqual(send.send(FakeGateway(), "m1", "سؤال")["text"], "تمام")

    def test_the_answer_carries_the_cost(self):
        self.assertEqual(send.send(FakeGateway(), "m1", "سؤال")["neurons"], 9.32)

    def test_the_answer_carries_what_is_left(self):
        self.assertEqual(send.send(FakeGateway(), "m1", "سؤال")["remaining"], 9990)

    def test_the_line_says_it_went(self):
        self.assertIn("اتبعتت", send.send(FakeGateway(), "m1", "سؤال")["line"])


class RefusedPartTests(unittest.TestCase):
    def test_a_refused_image_is_reported(self):
        answer = send.send(FakeGateway(), "m1", "شوف",
                           image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        self.assertEqual(answer["refused"][0]["kind"], "image")

    def test_a_refused_image_never_reaches_the_gateway(self):
        gateway = FakeGateway()
        send.send(gateway, "m1", "شوف",
                  image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        content = gateway.calls[0]["messages"][0]["content"]
        self.assertNotIn("image", content)

    def test_the_text_still_goes_beside_the_refusal(self):
        answer = send.send(FakeGateway(), "m1", "شوف",
                           image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        self.assertTrue(answer["sent"])

    def test_the_line_counts_the_refused(self):
        answer = send.send(FakeGateway(), "m1", "شوف",
                           image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        self.assertIn("مرفوضة", answer["line"])


class NothingToSendTests(unittest.TestCase):
    def test_an_empty_box_calls_no_gateway(self):
        gateway = FakeGateway()
        send.send(gateway, "m1", "")
        self.assertEqual(gateway.calls, [])

    def test_an_empty_box_is_not_ok(self):
        self.assertFalse(send.send(FakeGateway(), "m1", "")["ok"])

    def test_an_empty_box_says_the_gateway_was_not_called(self):
        self.assertEqual(send.send(FakeGateway(), "m1", "")["line"], send.NOTHING)

    def test_all_refused_and_no_text_calls_no_gateway(self):
        gateway = FakeGateway()
        send.send(gateway, "m1", "", image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        self.assertEqual(gateway.calls, [])

    def test_the_refusal_still_comes_back(self):
        answer = send.send(FakeGateway(), "m1", "",
                           image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        self.assertEqual(answer["refused"][0]["kind"], "image")


class GatewayRefusalTests(unittest.TestCase):
    def test_a_refused_call_is_not_ok(self):
        answer = send.send(FakeGateway({"ok": False, "reason": "خلصت الحصة"}), "m1", "سؤال")
        self.assertFalse(answer["ok"])

    def test_the_reason_is_passed_on(self):
        answer = send.send(FakeGateway({"ok": False, "reason": "خلصت الحصة"}), "m1", "سؤال")
        self.assertEqual(answer["reason"], "خلصت الحصة")

    def test_the_reason_is_in_the_line(self):
        answer = send.send(FakeGateway({"ok": False, "reason": "خلصت الحصة"}), "m1", "سؤال")
        self.assertIn("خلصت الحصة", answer["line"])

    def test_a_refused_call_is_not_retried(self):
        gateway = FakeGateway({"ok": False, "reason": "خلصت الحصة"})
        send.send(gateway, "m1", "سؤال")
        self.assertEqual(len(gateway.calls), 1)

    def test_the_cost_is_zero_when_nothing_went(self):
        answer = send.send(FakeGateway({"ok": False, "reason": "خلصت الحصة"}), "m1", "سؤال")
        self.assertEqual(answer["neurons"], 0)

    def test_the_refusals_still_come_back(self):
        answer = send.send(FakeGateway({"ok": False, "reason": "خلصت الحصة"}), "m1", "سؤال",
                           image={"mime": "image/gif", "bytes": 100, "width": 8, "height": 8})
        self.assertEqual(answer["refused"][0]["kind"], "image")


class RefusalTests(unittest.TestCase):
    def test_a_missing_gateway_is_refused(self):
        with self.assertRaises(ValueError):
            send.send(None, "m1", "سؤال")

    def test_a_gateway_without_ask_is_refused(self):
        with self.assertRaises(ValueError):
            send.send(object(), "m1", "سؤال")

    def test_a_gateway_that_answers_with_something_else_is_refused(self):
        class Odd(object):
            def ask(self, model, messages, kind="chat"):
                return "تمام"
        with self.assertRaises(ValueError):
            send.send(Odd(), "m1", "سؤال")

    def test_an_unknown_attachment_name_is_refused(self):
        with self.assertRaises(ValueError):
            send.send(FakeGateway(), "m1", "سؤال", video={"mime": "video/mp4"})


class LineTests(unittest.TestCase):
    def test_the_line_for_a_refused_call(self):
        self.assertIn("مات", send.describe(False, [], ""))

    def test_the_line_for_a_refused_call_with_nothing_said(self):
        self.assertEqual(send.describe(False, [], ""), "الرسالة ماتبعتتش.")

    def test_the_line_for_a_sent_call(self):
        self.assertEqual(send.describe(True, [], ""), "الرسالة اتبعتت.")

    def test_the_line_counts_the_refused_on_a_sent_call(self):
        self.assertIn("1", send.describe(True, [{"kind": "image"}]))

    def test_the_line_counts_the_refused_on_a_refused_call(self):
        self.assertIn("1", send.describe(False, [{"kind": "image"}]))


class SourceTests(unittest.TestCase):
    def test_the_module_opens_no_network(self):
        source = (LIB / "chat_send.py").read_text(encoding="utf-8")
        for name in ("import socket", "urllib", "http", "requests", "subprocess", "open("):
            self.assertNotIn(name, source)

    def test_the_module_uses_the_composer(self):
        source = (LIB / "chat_send.py").read_text(encoding="utf-8")
        self.assertIn("chat_message", source)


if __name__ == "__main__":
    unittest.main()
