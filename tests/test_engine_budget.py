"""The engine stays inside its share, and gives everything back when a game starts."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import engine_budget as budget


def model(ram=4000, vram=2000):
    return {"ram_mb": ram, "vram_mb": vram}


class LimitsTests(unittest.TestCase):
    def test_the_default_share_is_a_part_of_memory(self):
        self.assertEqual(budget.limits(16000, 8000)["cap_percent"], budget.DEFAULT_CAP)

    def test_a_reserve_is_kept_free(self):
        allowed = budget.limits(16000, 8000)
        self.assertEqual(allowed["ram_mb"], int(16000 * 70 / 100) - budget.RESERVE_MB)

    def test_graphics_memory_follows_the_share(self):
        self.assertEqual(budget.limits(16000, 8000)["vram_mb"], int(8000 * 70 / 100))

    def test_a_game_leaves_no_budget(self):
        self.assertEqual(budget.limits(16000, 8000, game=True)["ram_mb"], 0)

    def test_a_game_pauses_the_engine(self):
        self.assertTrue(budget.limits(16000, 8000, game=True)["paused"])

    def test_a_share_below_the_minimum_is_refused(self):
        with self.assertRaises(ValueError):
            budget.limits(16000, 8000, cap_percent=5)

    def test_a_share_above_the_maximum_is_refused(self):
        with self.assertRaises(ValueError):
            budget.limits(16000, 8000, cap_percent=99)

    def test_memory_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            budget.limits("lots", 8000)

    def test_a_game_flag_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            budget.limits(16000, 8000, game="maybe")

    def test_a_small_machine_never_gives_a_negative_budget(self):
        self.assertGreaterEqual(budget.limits(1024, 512)["ram_mb"], 0)


class CheckTests(unittest.TestCase):
    def test_a_small_model_fits(self):
        self.assertEqual(budget.check(model(4000, 2000), 16000, 8000)["state"], budget.OK)

    def test_a_model_over_the_memory_budget_is_refused(self):
        self.assertEqual(budget.check(model(20000, 2000), 16000, 8000)["state"], budget.REFUSED)

    def test_a_model_over_the_graphics_budget_is_refused(self):
        self.assertEqual(budget.check(model(4000, 9000), 16000, 8000)["state"], budget.REFUSED)

    def test_a_refusal_names_the_budget_it_beat(self):
        self.assertIn("budget", budget.check(model(20000, 2000), 16000, 8000)["reason"])

    def test_nothing_is_loaded_while_a_game_runs(self):
        self.assertEqual(budget.check(model(1000, 500), 16000, 8000, game=True)["state"],
                         budget.REFUSED)

    def test_a_game_refusal_says_the_engine_is_paused(self):
        self.assertTrue(budget.check(model(1000, 500), 16000, 8000, game=True)["paused"])

    def test_a_smaller_share_refuses_a_model_that_fitted_before(self):
        self.assertEqual(budget.check(model(9000, 2000), 16000, 8000, cap_percent=30)["state"],
                         budget.REFUSED)

    def test_a_model_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            budget.check("big", 16000, 8000)

    def test_a_model_without_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            budget.check({"ram_mb": "lots", "vram_mb": 1}, 16000, 8000)


class PauseTests(unittest.TestCase):
    def test_a_game_stops_the_engine(self):
        self.assertTrue(budget.must_pause(True)["pause"])

    def test_no_game_lets_the_engine_run(self):
        self.assertFalse(budget.must_pause(False)["pause"])

    def test_a_game_flag_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            budget.must_pause(1)


class ReleaseTests(unittest.TestCase):
    def test_what_was_held_is_handed_back(self):
        self.assertEqual(budget.release({"ram_mb": 4000, "vram_mb": 2000})["freed_mb"], 6000)

    def test_nothing_held_frees_nothing(self):
        self.assertEqual(budget.release({})["freed_mb"], 0)

    def test_a_release_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            budget.release(4000)


class DescribeTests(unittest.TestCase):
    def test_a_load_is_reported(self):
        result = budget.check(model(1000, 500), 16000, 8000)
        self.assertTrue(budget.describe(result).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        result = budget.check(model(20000, 2000), 16000, 8000)
        self.assertTrue(budget.describe(result).startswith("Nothing loaded:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            budget.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
