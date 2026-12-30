"""The engine waits its turn, and the benchmark never eats the chat's share."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import call_pace as pace


DAY = 1700000000 - (1700000000 % 86400)
NOW = DAY + 3600


def call(ts, neurons=9, kind="chat"):
    return {"ts": ts, "neurons": neurons, "kind": kind}


class DayTests(unittest.TestCase):
    def test_midnight_is_a_multiple_of_a_day(self):
        self.assertEqual(pace.day_start(NOW) % 86400, 0)

    def test_midnight_comes_before_the_moment(self):
        self.assertLessEqual(pace.day_start(NOW), NOW)

    def test_a_call_before_midnight_is_not_today(self):
        self.assertEqual(pace.today([call(DAY - 1)], NOW), [])

    def test_a_call_after_midnight_is_today(self):
        self.assertEqual(len(pace.today([call(DAY + 5)], NOW)), 1)

    def test_a_call_in_the_future_is_not_counted_as_today(self):
        self.assertEqual(pace.today([call(NOW + 10)], NOW), [])

    def test_negative_time_is_refused(self):
        with self.assertRaises(ValueError):
            pace.day_start(-1)

    def test_a_true_is_not_a_time(self):
        with self.assertRaises(ValueError):
            pace.day_start(True)


class SpendTests(unittest.TestCase):
    def test_nothing_spent_on_an_empty_ledger(self):
        self.assertEqual(pace.spent([], NOW), 0)

    def test_neurons_add_up(self):
        self.assertEqual(pace.spent([call(DAY + 1, 5), call(DAY + 2, 7)], NOW), 12)

    def test_only_the_benchmark_is_counted_for_the_benchmark(self):
        ledger = [call(DAY + 1, 5), call(DAY + 2, 7, "benchmark")]
        self.assertEqual(pace.spent(ledger, NOW, "benchmark"), 7)

    def test_yesterday_does_not_count(self):
        self.assertEqual(pace.spent([call(DAY - 10, 500)], NOW), 0)

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([], NOW, "video")

    def test_a_call_without_a_time_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([{"neurons": 5}], NOW)

    def test_a_call_without_neurons_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([{"ts": NOW}], NOW)

    def test_a_negative_neuron_count_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([call(NOW, -1)], NOW)

    def test_a_true_neuron_count_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([call(NOW, True)], NOW)

    def test_a_fractional_neuron_count_is_kept(self):
        self.assertEqual(pace.spent([call(NOW, 9.32)], NOW), 9.32)

    def test_a_fractional_neuron_count_is_not_rounded(self):
        self.assertAlmostEqual(pace.spent([call(NOW, 9.32), call(NOW, 0.68)], NOW), 10.0)

    def test_a_ledger_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent({"ts": NOW}, NOW)

    def test_a_call_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([NOW], NOW)

    def test_an_unknown_kind_on_a_call_is_refused(self):
        with self.assertRaises(ValueError):
            pace.spent([{"ts": NOW, "neurons": 1, "kind": "video"}], NOW)


class PaceTests(unittest.TestCase):
    def test_the_first_call_of_the_day_goes(self):
        self.assertTrue(pace.pace([], NOW)["allowed"])

    def test_a_call_right_after_another_waits(self):
        answer = pace.pace([call(NOW - 1)], NOW)
        self.assertEqual(answer["state"], pace.WAIT)

    def test_the_wait_is_the_rest_of_the_gap(self):
        self.assertEqual(pace.pace([call(NOW - 1)], NOW)["wait_s"], 2)

    def test_a_call_after_the_gap_goes(self):
        self.assertTrue(pace.pace([call(NOW - 3)], NOW)["allowed"])

    def test_too_many_calls_in_a_minute_wait(self):
        ledger = [call(NOW - 40 + i * 5) for i in range(6)]
        answer = pace.pace(ledger, NOW)
        self.assertEqual(answer["state"], pace.WAIT)

    def test_the_minute_wait_ends_with_the_oldest_call(self):
        ledger = [call(NOW - 40 + i * 5) for i in range(6)]
        self.assertEqual(pace.pace(ledger, NOW)["wait_s"], 20)

    def test_a_minute_that_has_room_goes(self):
        ledger = [call(NOW - 40 + i * 5) for i in range(5)]
        self.assertTrue(pace.pace(ledger, NOW)["allowed"])

    def test_the_daily_ceiling_refuses(self):
        ledger = [call(NOW - 600 - i * 10, 1000) for i in range(10)]
        answer = pace.pace(ledger, NOW)
        self.assertEqual(answer["state"], pace.REFUSED)

    def test_the_daily_refusal_says_how_long_until_reset(self):
        ledger = [call(NOW - 600 - i * 10, 1000) for i in range(10)]
        self.assertEqual(pace.pace(ledger, NOW)["wait_s"], DAY + 86400 - NOW)

    def test_the_daily_refusal_mentions_the_reset(self):
        ledger = [call(NOW - 600 - i * 10, 1000) for i in range(10)]
        self.assertIn("٠٠:٠٠", pace.pace(ledger, NOW)["reason"])

    def test_a_benchmark_stops_at_its_own_cap(self):
        ledger = [call(NOW - 600, 5000, "benchmark")]
        answer = pace.pace(ledger, NOW, "benchmark")
        self.assertEqual(answer["state"], pace.REFUSED)

    def test_the_benchmark_cap_leaves_the_chat_alone(self):
        ledger = [call(NOW - 600, 5000, "benchmark")]
        self.assertTrue(pace.pace(ledger, NOW, "chat")["allowed"])

    def test_the_benchmark_cap_is_not_a_wait(self):
        ledger = [call(NOW - 600, 5000, "benchmark")]
        self.assertEqual(pace.pace(ledger, NOW, "benchmark")["wait_s"], 0)

    def test_a_benchmark_under_its_cap_goes(self):
        ledger = [call(NOW - 600, 4000, "benchmark")]
        self.assertTrue(pace.pace(ledger, NOW, "benchmark")["allowed"])

    def test_an_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            pace.pace([], NOW, "video")

    def test_a_call_in_the_future_in_the_ledger_is_refused(self):
        with self.assertRaises(ValueError):
            pace.pace([call(NOW + 5)], NOW)

    def test_the_answer_says_which_state_it_is(self):
        self.assertEqual(pace.pace([], NOW)["state"], pace.ALLOWED)

    def test_the_answer_always_carries_a_reason(self):
        self.assertTrue(pace.pace([], NOW)["reason"])


class RemainingTests(unittest.TestCase):
    def test_a_fresh_day_has_the_whole_budget(self):
        self.assertEqual(pace.remaining([], NOW)["neurons_left"], pace.DAY_NEURONS)

    def test_the_budget_shrinks_with_the_neurons_spent(self):
        left = pace.remaining([call(NOW - 600, 100)], NOW)["neurons_left"]
        self.assertEqual(left, pace.DAY_NEURONS - 100)

    def test_the_benchmark_has_its_own_share(self):
        self.assertEqual(pace.remaining([], NOW)["benchmark_left"], pace.BENCHMARK_NEURONS)

    def test_the_benchmark_share_goes_down_only_with_the_benchmark(self):
        left = pace.remaining([call(NOW - 600, 100)], NOW)["benchmark_left"]
        self.assertEqual(left, pace.BENCHMARK_NEURONS)

    def test_the_minute_has_room_for_the_rest(self):
        self.assertEqual(pace.remaining([], NOW)["calls_left_this_minute"], pace.PER_MINUTE)

    def test_a_full_minute_has_no_room_left(self):
        ledger = [call(NOW - 10) for _ in range(pace.PER_MINUTE)]
        self.assertEqual(pace.remaining(ledger, NOW)["calls_left_this_minute"], 0)

    def test_nothing_goes_below_zero(self):
        ledger = [call(NOW - 600, 20000)]
        self.assertEqual(pace.remaining(ledger, NOW)["neurons_left"], 0)


class DescribeTests(unittest.TestCase):
    def test_an_allowed_answer_reads_as_a_yes(self):
        self.assertIn("دلوقتي", pace.describe(pace.pace([], NOW)))

    def test_a_wait_answer_names_the_seconds(self):
        text = pace.describe(pace.pace([call(NOW - 1)], NOW))
        self.assertIn("2", text)

    def test_a_refused_answer_reads_as_a_no(self):
        ledger = [call(NOW - 600 - i * 10, 1000) for i in range(10)]
        self.assertIn("مش هينفع", pace.describe(pace.pace(ledger, NOW)))

    def test_an_unknown_answer_is_refused(self):
        with self.assertRaises(ValueError):
            pace.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
