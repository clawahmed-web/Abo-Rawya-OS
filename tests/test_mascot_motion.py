"""The mascot's own motions: what starts, what must finish first, and what it needs."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import mascot_motion as motion


def running(name, elapsed=0):
    return {"motion": name, "elapsed": elapsed}


class SpecTests(unittest.TestCase):
    def test_the_seven_motions_are_the_ones_asked_for(self):
        self.assertEqual(set(motion.MOTIONS),
                         {"sleep", "wake", "eat", "curiosity", "approach", "hide", "chase"})

    def test_every_motion_has_limits(self):
        for name in motion.MOTIONS:
            spec = motion.spec(name)
            self.assertLessEqual(spec["min"], spec["max"])
            self.assertGreater(spec["min"], 0)

    def test_an_unknown_motion_has_no_spec(self):
        with self.assertRaises(ValueError):
            motion.spec("teleport")

    def test_eating_needs_food(self):
        self.assertEqual(motion.needs("eat"), ("food",))

    def test_chasing_needs_a_target(self):
        self.assertIn("target", motion.needs("chase"))

    def test_approaching_needs_a_target(self):
        self.assertIn("target", motion.needs("approach"))

    def test_sleeping_needs_nothing(self):
        self.assertEqual(motion.needs("sleep"), ())

    def test_waking_cannot_be_cut_short(self):
        self.assertFalse(motion.interruptible("wake"))

    def test_hiding_can_be_cut_short(self):
        self.assertTrue(motion.interruptible("hide"))


class DurationTests(unittest.TestCase):
    def test_a_short_length_keeps_the_minimum(self):
        self.assertEqual(motion.duration("curiosity", 0.1), motion.spec("curiosity")["min"])

    def test_a_long_length_keeps_the_maximum(self):
        self.assertEqual(motion.duration("curiosity", 5.0), motion.spec("curiosity")["max"])

    def test_a_length_in_between_is_used(self):
        self.assertEqual(motion.duration("hide", 0.5), 15)

    def test_a_length_of_nothing_is_refused(self):
        with self.assertRaises(ValueError):
            motion.duration("hide", 0)

    def test_a_length_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            motion.duration("hide", "long")


class StartTests(unittest.TestCase):
    def test_a_motion_can_start_when_nothing_runs(self):
        result = motion.start({"motion": None, "elapsed": 0}, "curiosity")
        self.assertEqual(result["result"], motion.OK)
        self.assertEqual(result["state"], "curiosity")

    def test_the_same_motion_twice_is_refused(self):
        result = motion.start(running("curiosity", 2), "curiosity")
        self.assertEqual(result["result"], motion.REFUSED)

    def test_a_motion_that_cannot_be_cut_short_blocks_the_next(self):
        result = motion.start(running("wake", 1), "curiosity")
        self.assertEqual(result["result"], motion.REFUSED)
        self.assertEqual(result["state"], "wake")

    def test_a_motion_that_can_be_cut_short_lets_the_next_start(self):
        result = motion.start(running("hide", 3), "curiosity")
        self.assertEqual(result["result"], motion.OK)

    def test_eating_without_food_is_refused(self):
        self.assertEqual(motion.start({"motion": None}, "eat")["result"], motion.REFUSED)

    def test_eating_with_food_starts(self):
        self.assertEqual(motion.start({"motion": None}, "eat", {"food": True})["result"], motion.OK)

    def test_chasing_without_a_target_is_refused(self):
        self.assertEqual(motion.start({"motion": None}, "chase")["result"], motion.REFUSED)

    def test_a_started_motion_says_how_long_it_runs(self):
        result = motion.start({"motion": None}, "sleep")
        self.assertEqual(result["runs"], motion.duration("sleep"))

    def test_an_unknown_motion_cannot_start(self):
        with self.assertRaises(ValueError):
            motion.start({"motion": None}, "teleport")

    def test_a_state_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            motion.start("curiosity", "hide")


class FinishTests(unittest.TestCase):
    def test_a_motion_that_has_run_its_length_finishes(self):
        result = motion.finish(running("curiosity", 5), "curiosity")
        self.assertEqual(result["result"], motion.OK)
        self.assertIsNone(result["state"])

    def test_a_motion_that_is_too_short_cannot_finish(self):
        self.assertEqual(motion.finish(running("sleep", 3))["result"], motion.REFUSED)

    def test_finishing_when_nothing_runs_is_refused(self):
        self.assertEqual(motion.finish({"motion": None})["result"], motion.REFUSED)

    def test_finishing_another_motion_is_refused(self):
        result = motion.finish(running("curiosity", 5), "hide")
        self.assertEqual(result["result"], motion.REFUSED)

    def test_finishing_without_a_name_ends_what_runs(self):
        self.assertEqual(motion.finish(running("hide", 4))["result"], motion.OK)


class TickTests(unittest.TestCase):
    def test_time_adds_up(self):
        self.assertEqual(motion.tick(running("sleep", 5), 3)["elapsed"], 8)

    def test_time_can_stand_still(self):
        self.assertEqual(motion.tick(running("sleep", 5))["elapsed"], 6)

    def test_going_backwards_in_time_is_refused(self):
        with self.assertRaises(ValueError):
            motion.tick(running("sleep", 5), -1)


class DescribeTests(unittest.TestCase):
    def test_a_start_is_reported(self):
        self.assertTrue(motion.describe(motion.start({"motion": None}, "hide")).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        self.assertTrue(motion.describe(motion.start({"motion": None}, "eat")).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            motion.describe({"result": "maybe"})


if __name__ == "__main__":
    unittest.main()
