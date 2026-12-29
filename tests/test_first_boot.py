"""The first start asks a few questions, finishes only when answered, and keeps no password."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import first_boot


def answered():
    return {"language": "ar", "region": "Africa/Cairo", "keyboard": "ar",
            "network": "wifi", "account": {"set": True},
            "privacy": {"telemetry": False, "crash_reports": True}}


class StepTests(unittest.TestCase):
    def test_the_questions_are_in_a_fixed_order(self):
        self.assertEqual([step["id"] for step in first_boot.steps()],
                         ["language", "region", "keyboard", "network",
                          "account", "privacy", "engine"])

    def test_the_engine_question_is_the_only_optional_one(self):
        optional = [step["id"] for step in first_boot.steps() if not step["required"]]
        self.assertEqual(optional, ["engine"])

    def test_the_first_question_is_the_language(self):
        self.assertEqual(first_boot.Setup().next_step(), "language")


class AnswerTests(unittest.TestCase):
    def test_an_arabic_language_is_accepted(self):
        self.assertEqual(first_boot.Setup().answer("language", "ar"), "ar")

    def test_an_unknown_language_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("language", "klingon")

    def test_a_region_like_cairo_is_accepted(self):
        self.assertEqual(first_boot.Setup().answer("region", "Africa/Cairo"), "Africa/Cairo")

    def test_a_region_without_an_area_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("region", "Cairo")

    def test_an_unknown_keyboard_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("keyboard", "dvorak-1999")

    def test_a_network_answer_must_be_one_of_the_three(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("network", "carrier-pigeon")

    def test_no_network_yet_is_allowed(self):
        self.assertEqual(first_boot.Setup().answer("network", "later"), "later")

    def test_a_step_that_does_not_exist_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("favourite-colour", "blue")


class PasswordTests(unittest.TestCase):
    def test_a_password_offered_to_setup_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("account", {"set": True, "password": "hunter2"})

    def test_the_refusal_explains_where_the_password_belongs(self):
        with self.assertRaises(ValueError) as caught:
            first_boot.Setup().answer("account", {"password": "hunter2"})
        self.assertIn("كلمة السر", str(caught.exception))

    def test_the_account_step_only_records_that_it_was_set(self):
        self.assertEqual(first_boot.Setup().answer("account", {"set": True}), {"set": True})

    def test_an_account_step_without_the_fact_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("account", {"set": False})

    def test_the_summary_says_no_password_was_kept(self):
        setup = first_boot.Setup(answered())
        self.assertFalse(setup.summary()["password_kept"])


class PrivacyTests(unittest.TestCase):
    def test_privacy_starts_switched_off(self):
        kept = first_boot.Setup().answer("privacy", {})
        self.assertFalse(kept["telemetry"])
        self.assertFalse(kept["crash_reports"])

    def test_crash_reports_can_be_switched_on(self):
        kept = first_boot.Setup().answer("privacy", {"crash_reports": True})
        self.assertTrue(kept["crash_reports"])

    def test_a_privacy_answer_that_is_not_a_flag_is_refused(self):
        with self.assertRaises(ValueError):
            first_boot.Setup().answer("privacy", {"telemetry": "yes"})


class FinishTests(unittest.TestCase):
    def test_setup_does_not_finish_with_a_required_answer_missing(self):
        setup = first_boot.Setup({"language": "ar"})
        answer = setup.finish()
        self.assertFalse(answer["finished"])
        self.assertEqual(answer["reason"], "missing_answers")

    def test_the_refusal_names_what_is_missing(self):
        answer = first_boot.Setup({"language": "ar"}).finish()
        self.assertIn("region", answer["missing"])
        self.assertIn("الإعداد لسه ناقص", answer["message"])

    def test_a_full_setup_finishes(self):
        answer = first_boot.Setup(answered()).finish()
        self.assertTrue(answer["finished"])

    def test_the_optional_engine_question_is_not_needed_to_finish(self):
        answer = first_boot.Setup(answered()).finish()
        self.assertTrue(answer["finished"])

    def test_the_summary_carries_what_was_chosen(self):
        summary = first_boot.Setup(answered()).summary()
        self.assertEqual(summary["region"], "Africa/Cairo")
        self.assertTrue(summary["account_set"])
        self.assertTrue(summary["crash_reports"])

    def test_the_summary_never_says_the_engine_is_ready(self):
        setup = first_boot.Setup(answered())
        setup.answer("engine", {"choice": "Cloudflare Workers AI"})
        self.assertFalse(setup.summary()["engine_ready"])

    def test_progress_says_where_the_questions_got_to(self):
        setup = first_boot.Setup({"language": "ar", "region": "Africa/Cairo"})
        progress = setup.progress()
        self.assertEqual(progress["answered"], 2)
        self.assertEqual(progress["next"], "keyboard")
        self.assertFalse(progress["complete"])


if __name__ == "__main__":
    unittest.main()
