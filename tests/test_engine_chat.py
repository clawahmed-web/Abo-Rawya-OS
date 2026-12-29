"""The conversation keeps what was said, sends only what fits, and invents nothing."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import engine_chat as chat


def answer(text="تمام", spent=5):
    return {"ok": True, "text": text, "spent": spent}


class TurnTests(unittest.TestCase):
    def test_a_question_is_kept(self):
        talk = chat.Conversation()
        talk.add("user", "إزيك؟")
        self.assertEqual(len(talk.turns), 1)

    def test_a_turn_from_nobody_is_refused(self):
        with self.assertRaises(ValueError):
            chat.Conversation().add("owner", "إزيك؟")

    def test_an_empty_turn_is_refused(self):
        with self.assertRaises(ValueError):
            chat.Conversation().add("user", "  ")

    def test_the_last_question_is_the_newest_one(self):
        talk = chat.Conversation()
        talk.add("user", "أول سؤال")
        talk.add("assistant", "رد")
        talk.add("user", "تاني سؤال")
        self.assertEqual(talk.last_question(), "تاني سؤال")

    def test_clearing_says_how_many_went(self):
        talk = chat.Conversation()
        talk.add("user", "أ")
        talk.add("assistant", "ب")
        self.assertEqual(talk.clear(), 2)
        self.assertEqual(talk.turns, [])


class SendingTests(unittest.TestCase):
    def test_the_system_line_goes_first(self):
        talk = chat.Conversation(system="إنت مساعد أبو راوي")
        talk.add("user", "إزيك؟")
        sent = talk.messages()
        self.assertEqual(sent[0]["role"], "system")

    def test_a_conversation_without_a_system_line_sends_none(self):
        talk = chat.Conversation()
        talk.add("user", "إزيك؟")
        self.assertEqual([turn["role"] for turn in talk.messages()], ["user"])

    def test_a_long_conversation_is_trimmed_from_the_oldest_end(self):
        talk = chat.Conversation(max_chars=200)
        talk.add("user", "ا" * 120)
        talk.add("assistant", "ب" * 60)
        talk.add("user", "آخر سؤال")
        sent = talk.messages()
        self.assertLessEqual(sum(len(turn["content"]) for turn in sent), 200)

    def test_the_newest_question_is_never_dropped(self):
        talk = chat.Conversation(max_chars=200)
        talk.add("user", "ق" * 300)
        sent = talk.messages()
        self.assertEqual(sent[-1]["content"], "ق" * 300)

    def test_too_many_turns_are_trimmed(self):
        talk = chat.Conversation(max_turns=4)
        for n in range(10):
            talk.add("user" if n % 2 == 0 else "assistant", "دور {}".format(n))
        self.assertLessEqual(len(talk.messages()), 4)

    def test_a_character_limit_that_is_too_small_is_refused(self):
        with self.assertRaises(ValueError):
            chat.Conversation(max_chars=50)


class AskTests(unittest.TestCase):
    def test_a_good_answer_is_kept_in_the_conversation(self):
        talk = chat.Conversation()
        result = talk.ask("إزيك؟", lambda messages, **kwargs: answer("الحمد لله"))
        self.assertTrue(result["ok"])
        self.assertEqual(len(talk.turns), 2)

    def test_the_question_goes_to_the_engine(self):
        seen = []

        def engine_ask(messages, **kwargs):
            seen.append(messages[-1]["content"])
            return answer()

        chat.Conversation().ask("قوللي حاجة", engine_ask)
        self.assertEqual(seen, ["قوللي حاجة"])

    def test_the_engine_is_handed_the_whole_conversation(self):
        seen = []

        def engine_ask(messages, **kwargs):
            seen.append(len(messages))
            return answer()

        talk = chat.Conversation()
        talk.add("user", "أول")
        talk.add("assistant", "رد")
        talk.ask("تاني", engine_ask)
        self.assertEqual(seen, [3])

    def test_a_stop_keeps_the_question_and_adds_no_answer(self):
        talk = chat.Conversation()
        result = talk.ask("إزيك؟", lambda messages, **kwargs: {"ok": False, "reason": "daily_free_limit"})
        self.assertFalse(result["ok"])
        self.assertEqual(len(talk.turns), 1)
        self.assertEqual(talk.turns[0]["role"], "user")

    def test_the_stop_reason_and_message_are_passed_through(self):
        talk = chat.Conversation()
        result = talk.ask("إزيك؟", lambda messages, **kwargs: {
            "ok": False, "reason": "no_credentials", "message": "محتاج حسابك"})
        self.assertEqual(result["reason"], "no_credentials")
        self.assertEqual(result["message"], "محتاج حسابك")

    def test_what_the_answer_cost_is_passed_through(self):
        result = chat.Conversation().ask("إزيك؟", lambda messages, **kwargs: answer(spent=12))
        self.assertEqual(result["spent"], 12)

    def test_the_extra_options_reach_the_engine_call(self):
        seen = {}

        def engine_ask(messages, **kwargs):
            seen.update(kwargs)
            return answer()

        chat.Conversation().ask("إزيك؟", engine_ask, model="m", max_tokens=99)
        self.assertEqual(seen["model"], "m")
        self.assertEqual(seen["max_tokens"], 99)

    def test_an_engine_call_that_is_not_a_function_is_refused(self):
        with self.assertRaises(ValueError):
            chat.Conversation().ask("إزيك؟", "ask")


class HistoryTests(unittest.TestCase):
    def test_the_history_is_oldest_first(self):
        talk = chat.Conversation()
        talk.add("user", "أول")
        talk.add("assistant", "تاني")
        self.assertEqual([turn["content"] for turn in talk.history()], ["أول", "تاني"])

    def test_a_limit_takes_the_newest_turns(self):
        talk = chat.Conversation()
        for n in range(5):
            talk.add("user", "دور {}".format(n))
        self.assertEqual(talk.history(limit=2)[-1]["content"], "دور 4")

    def test_the_report_says_what_a_send_would_carry(self):
        talk = chat.Conversation(system="مساعد")
        talk.add("user", "إزيك؟")
        report = talk.report()
        self.assertEqual(report["turns"], 1)
        self.assertEqual(report["sending"], 2)
        self.assertTrue(report["has_system"])


if __name__ == "__main__":
    unittest.main()
