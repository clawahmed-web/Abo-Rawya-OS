"""The engine runs on Cloudflare's free allowance, and stops before it is crossed."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import cloud_engine as engine

GRANITE = "@cf/ibm-granite/granite-4.0-h-micro"
LLAMA_3B = "@cf/meta/llama-3.2-3b-instruct"
ACCOUNT = "0123456789abcdef0123456789abcdef"


def messages(text="ازيك"):
    return [{"role": "user", "content": text}]


class CatalogueTests(unittest.TestCase):
    def test_the_free_allowance_is_ten_thousand_neurons(self):
        self.assertEqual(engine.FREE_NEURONS_PER_DAY, 10000)

    def test_the_allowance_resets_at_midnight_utc(self):
        self.assertIn("00:00 UTC", engine.RESET_NOTE)

    def test_every_model_carries_its_licence_and_where_it_came_from(self):
        for model_id, spec in engine.MODELS.items():
            self.assertTrue(spec["licence"], model_id)
            self.assertTrue(spec["licence_source"].startswith("http"), model_id)

    def test_the_prices_match_cloudflares_published_ones(self):
        self.assertEqual(engine.get_model(GRANITE)["neurons_in"], 1542)
        self.assertEqual(engine.get_model(GRANITE)["neurons_out"], 10158)
        self.assertEqual(engine.get_model(LLAMA_3B)["neurons_in"], 4625)
        self.assertEqual(engine.get_model(LLAMA_3B)["neurons_out"], 30475)

    def test_granite_is_apache_and_llama_is_the_community_licence(self):
        self.assertEqual(engine.get_model(GRANITE)["licence"], "Apache-2.0")
        self.assertIn("Llama 3.2 Community", engine.get_model(LLAMA_3B)["licence"])

    def test_an_unknown_model_is_refused(self):
        with self.assertRaises(ValueError):
            engine.get_model("@cf/nobody/nothing-here")

    def test_an_empty_model_id_is_refused(self):
        with self.assertRaises(ValueError):
            engine.get_model("  ")

    def test_the_default_model_is_one_of_the_free_ones(self):
        self.assertIn(engine.DEFAULT_MODEL, engine.MODELS)
        self.assertFalse(engine.get_model(engine.DEFAULT_MODEL)["needs_paid_billing"])

    def test_usable_models_come_cheapest_first(self):
        costs = [spec["neurons_out"] for spec in engine.usable_models()]
        self.assertEqual(costs, sorted(costs))


class PaidBillingTests(unittest.TestCase):
    def test_a_model_that_needs_a_billing_method_is_recognised(self):
        self.assertTrue(engine.needs_paid_billing("@cf/moonshotai/kimi-k2.6"))
        self.assertTrue(engine.needs_paid_billing("@cf/zai/glm-5.3"))
        self.assertTrue(engine.needs_paid_billing("@cf/deepseek-ai/deepseek-v4-chat"))

    def test_a_free_model_is_not_mistaken_for_a_paid_one(self):
        self.assertFalse(engine.needs_paid_billing(GRANITE))

    def test_a_paid_model_is_never_planned(self):
        answer = engine.plan("@cf/moonshotai/kimi-k2.6", 1000)
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["reason"], "paid_billing_required")

    def test_the_paid_refusal_says_whose_word_is_needed(self):
        answer = engine.plan("@cf/zai/glm-5.2", 1000)
        self.assertEqual(answer["message"], engine.PAID_MODEL_MESSAGE)
        self.assertIn("كلمتك", answer["message"])

    def test_a_paid_model_is_never_put_into_a_request(self):
        with self.assertRaises(ValueError):
            engine.build_request("@cf/deepseek-ai/deepseek-v4-pro", messages())


class CostTests(unittest.TestCase):
    def test_one_million_input_tokens_cost_the_published_price(self):
        self.assertEqual(engine.neurons_for(GRANITE, 1000000, 0), 1542)

    def test_one_million_output_tokens_cost_the_published_price(self):
        self.assertEqual(engine.neurons_for(GRANITE, 0, 1000000), 10158)

    def test_input_and_output_are_added_together(self):
        self.assertEqual(engine.neurons_for(GRANITE, 500000, 500000), 5850)

    def test_a_partial_million_is_rounded_up(self):
        self.assertEqual(engine.neurons_for(GRANITE, 1, 0), 1)

    def test_an_empty_call_costs_nothing(self):
        self.assertEqual(engine.neurons_for(GRANITE, 0, 0), 0)

    def test_a_bigger_model_costs_more_for_the_same_call(self):
        small = engine.neurons_for(GRANITE, 2000, 500)
        big = engine.neurons_for(LLAMA_3B, 2000, 500)
        self.assertGreater(big, small)

    def test_negative_tokens_are_refused(self):
        with self.assertRaises(ValueError):
            engine.neurons_for(GRANITE, -1, 0)


class BudgetTests(unittest.TestCase):
    def test_a_fresh_day_has_the_whole_allowance(self):
        self.assertEqual(engine.NeuronBudget().remaining(), 10000)

    def test_spending_takes_from_what_is_left(self):
        budget = engine.NeuronBudget()
        self.assertTrue(budget.spend(4000))
        self.assertEqual(budget.remaining(), 6000)

    def test_the_allowance_cannot_be_spent_past_its_end(self):
        budget = engine.NeuronBudget()
        self.assertFalse(budget.spend(10001))
        self.assertEqual(budget.used, 0)

    def test_the_last_neuron_can_be_spent(self):
        budget = engine.NeuronBudget()
        self.assertTrue(budget.spend(10000))
        self.assertEqual(budget.remaining(), 0)

    def test_a_new_day_gives_the_allowance_back(self):
        budget = engine.NeuronBudget(used=9000, day="2026-12-28")
        self.assertTrue(budget.new_day("2026-12-29"))
        self.assertEqual(budget.remaining(), 10000)

    def test_the_same_day_keeps_what_was_spent(self):
        budget = engine.NeuronBudget(used=9000, day="2026-12-29")
        self.assertFalse(budget.new_day("2026-12-29"))
        self.assertEqual(budget.used, 9000)

    def test_a_day_that_goes_backwards_is_refused(self):
        budget = engine.NeuronBudget(used=10, day="2026-12-29")
        with self.assertRaises(ValueError):
            budget.new_day("2026-12-28")

    def test_more_neurons_used_than_the_allowance_is_refused(self):
        with self.assertRaises(ValueError):
            engine.NeuronBudget(used=10001)


class PlanTests(unittest.TestCase):
    def test_a_cheap_call_on_a_fresh_day_goes_ahead(self):
        answer = engine.plan(GRANITE, 2000, 500, engine.NeuronBudget())
        self.assertTrue(answer["allowed"])
        self.assertEqual(answer["reason"], "within_free_allowance")

    def test_the_plan_says_what_is_left_after_the_call(self):
        budget = engine.NeuronBudget()
        answer = engine.plan(GRANITE, 2000, 500, budget)
        self.assertEqual(answer["remaining_after"], budget.remaining() - answer["neurons"])

    def test_a_call_that_would_cross_the_limit_is_stopped(self):
        budget = engine.NeuronBudget(used=9900)
        answer = engine.plan(GRANITE, 1000000, 512, budget)
        self.assertFalse(answer["allowed"])
        self.assertEqual(answer["reason"], "daily_free_limit")

    def test_the_stop_tells_the_owner_plainly(self):
        answer = engine.plan(GRANITE, 1000000, 512, engine.NeuronBudget(used=9900))
        self.assertEqual(answer["message"], engine.STOP_MESSAGE)
        self.assertIn("رصيد المحرك المجاني", answer["message"])

    def test_the_stop_promises_no_payment(self):
        self.assertIn("مش هعمل أي دفع", engine.STOP_MESSAGE)

    def test_a_stopped_call_spends_nothing(self):
        budget = engine.NeuronBudget(used=9900)
        engine.plan(GRANITE, 1000000, 512, budget)
        self.assertEqual(budget.used, 9900)

    def test_the_last_affordable_call_is_allowed(self):
        budget = engine.NeuronBudget(used=9000)
        answer = engine.plan(GRANITE, 640000, 512, budget)
        self.assertTrue(answer["allowed"])
        self.assertLessEqual(answer["neurons"], budget.remaining())

    def test_output_tokens_are_capped(self):
        with self.assertRaises(ValueError):
            engine.plan(GRANITE, 10, engine.MAX_OUTPUT_TOKENS + 1)


class RequestTests(unittest.TestCase):
    def test_the_request_names_the_model_and_the_conversation(self):
        body = engine.build_request(GRANITE, messages("عايز أشوف الجدول"))
        self.assertEqual(body["model"], GRANITE)
        self.assertEqual(body["messages"][0]["content"], "عايز أشوف الجدول")

    def test_the_request_is_not_streamed_unless_asked(self):
        self.assertFalse(engine.build_request(GRANITE, messages())["stream"])

    def test_a_bad_role_is_refused(self):
        with self.assertRaises(ValueError):
            engine.build_request(GRANITE, [{"role": "owner", "content": "hi"}])

    def test_an_empty_message_is_refused(self):
        with self.assertRaises(ValueError):
            engine.build_request(GRANITE, [{"role": "user", "content": "   "}])

    def test_an_empty_conversation_is_refused(self):
        with self.assertRaises(ValueError):
            engine.build_request(GRANITE, [])

    def test_the_url_carries_the_account_and_the_model(self):
        url = engine.endpoint(ACCOUNT, GRANITE)
        self.assertIn(ACCOUNT, url)
        self.assertTrue(url.endswith("/ai/run/" + GRANITE))

    def test_an_account_id_that_is_not_32_hex_is_refused(self):
        with self.assertRaises(ValueError):
            engine.endpoint("abc123", GRANITE)


class AnswerTests(unittest.TestCase):
    def test_the_text_of_a_reply_is_read(self):
        answer = engine.read_answer({"success": True, "result": {"response": " تمام"}})
        self.assertTrue(answer["ok"])
        self.assertEqual(answer["text"], "تمام")

    def test_a_refused_call_carries_cloudflares_reason(self):
        answer = engine.read_answer({"success": False,
                                     "errors": [{"message": "out of Neurons"}]})
        self.assertFalse(answer["ok"])
        self.assertEqual(answer["error"], "out of Neurons")

    def test_a_reply_without_text_is_not_ok(self):
        self.assertFalse(engine.read_answer({"success": True, "result": {}})["ok"])


class CredentialTests(unittest.TestCase):
    def test_nothing_can_be_sent_without_the_owners_account(self):
        answer = engine.credentials({})
        self.assertFalse(answer["ready"])
        self.assertEqual(answer["missing"], ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"])

    def test_the_missing_credential_message_says_none_are_held(self):
        self.assertIn("مش معايا", engine.credentials({})["message"])

    def test_the_values_are_never_echoed_back(self):
        answer = engine.credentials({"CLOUDFLARE_ACCOUNT_ID": ACCOUNT,
                                     "CLOUDFLARE_API_TOKEN": "secret-token"})
        self.assertTrue(answer["ready"])
        self.assertNotIn("secret-token", str(answer))

    def test_status_shows_the_free_allowance_and_the_missing_keys(self):
        line = engine.status(engine.NeuronBudget(), {})
        self.assertEqual(line["free_per_day"], 10000)
        self.assertFalse(line["ready"])
        self.assertEqual(line["model"], engine.DEFAULT_MODEL)


if __name__ == "__main__":
    unittest.main()
