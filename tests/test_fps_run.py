"""A frame rate counts only with its settings, its driver and its place."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import fps_run

BASE = {
    "game": "Genshin Impact",
    "gpu": "RTX 3050",
    "driver": "550.54",
    "avg_fps": 58.2,
    "low_fps": 41.0,
    "measured_on": "bare-metal",
    "preset": "high",
    "resolution": "1920x1080",
    "minutes": 10,
}


def record(**changes):
    item = dict(BASE)
    item.update(changes)
    return item


class NameTests(unittest.TestCase):
    def test_a_missing_game_is_refused(self):
        self.assertEqual(fps_run.run(record(game=None))["reason"], fps_run.NO_GAME)

    def test_a_blank_game_is_refused(self):
        self.assertEqual(fps_run.run(record(game="  "))["reason"], fps_run.NO_GAME)

    def test_a_missing_gpu_is_refused(self):
        self.assertEqual(fps_run.run(record(gpu=None))["reason"], fps_run.NO_GPU)

    def test_a_missing_driver_is_refused(self):
        self.assertEqual(fps_run.run(record(driver=None))["reason"], fps_run.NO_DRIVER)

    def test_names_are_trimmed(self):
        self.assertEqual(fps_run.run(record(game="  Genshin Impact "))["game"], "Genshin Impact")

    def test_a_run_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            fps_run.run(["Genshin Impact"])


class NumberTests(unittest.TestCase):
    def test_a_missing_average_is_refused(self):
        self.assertEqual(fps_run.run(record(avg_fps=None))["reason"], fps_run.NO_AVG)

    def test_a_zero_average_is_refused(self):
        self.assertEqual(fps_run.run(record(avg_fps=0))["reason"], fps_run.NO_AVG)

    def test_a_word_average_is_refused(self):
        self.assertEqual(fps_run.run(record(avg_fps="60"))["reason"], fps_run.NO_AVG)

    def test_a_boolean_average_is_refused(self):
        self.assertEqual(fps_run.run(record(avg_fps=True))["reason"], fps_run.NO_AVG)

    def test_a_missing_low_is_refused(self):
        self.assertEqual(fps_run.run(record(low_fps=None))["reason"], fps_run.NO_LOW)

    def test_a_negative_low_is_refused(self):
        self.assertEqual(fps_run.run(record(low_fps=-1))["reason"], fps_run.NO_LOW)

    def test_a_slow_frame_above_the_average_is_refused(self):
        self.assertEqual(fps_run.run(record(avg_fps=30, low_fps=40))["reason"], fps_run.LOW_ABOVE_AVG)

    def test_a_slow_frame_equal_to_the_average_is_allowed(self):
        self.assertTrue(fps_run.run(record(avg_fps=60, low_fps=60))["ok"])

    def test_the_numbers_are_rounded_to_one_decimal(self):
        result = fps_run.run(record(avg_fps=58.26, low_fps=41.04))
        self.assertEqual(result["avg_fps"], 58.3)
        self.assertEqual(result["low_fps"], 41.0)


class PlaceTests(unittest.TestCase):
    def test_a_vm_run_is_refused(self):
        self.assertEqual(fps_run.run(record(measured_on="vm"))["reason"], fps_run.NOT_BARE_METAL)

    def test_a_run_copied_from_windows_is_refused(self):
        self.assertEqual(fps_run.run(record(measured_on="windows"))["reason"], fps_run.NOT_BARE_METAL)

    def test_a_missing_place_is_refused(self):
        item = record()
        del item["measured_on"]
        self.assertEqual(fps_run.run(item)["reason"], fps_run.NOT_BARE_METAL)

    def test_bare_metal_in_any_case_is_accepted(self):
        self.assertTrue(fps_run.run(record(measured_on="BARE-METAL"))["ok"])


class SettingTests(unittest.TestCase):
    def test_a_missing_preset_is_refused(self):
        self.assertEqual(fps_run.run(record(preset=None))["reason"], fps_run.BAD_PRESET)

    def test_an_unknown_preset_is_refused(self):
        self.assertEqual(fps_run.run(record(preset="cinematic"))["reason"], fps_run.BAD_PRESET)

    def test_a_custom_preset_is_allowed(self):
        self.assertTrue(fps_run.run(record(preset="custom"))["ok"])

    def test_a_bad_resolution_is_refused(self):
        self.assertEqual(fps_run.run(record(resolution="1080p"))["reason"], fps_run.BAD_RESOLUTION)

    def test_a_missing_resolution_is_refused(self):
        self.assertEqual(fps_run.run(record(resolution=None))["reason"], fps_run.BAD_RESOLUTION)

    def test_a_normal_resolution_is_accepted(self):
        self.assertEqual(fps_run.run(record(resolution="2560x1440"))["resolution"], "2560x1440")


class DurationTests(unittest.TestCase):
    def test_a_missing_duration_is_refused(self):
        self.assertEqual(fps_run.run(record(minutes=None))["reason"], fps_run.BAD_MINUTES)

    def test_a_short_run_is_refused(self):
        self.assertEqual(fps_run.run(record(minutes=0.5))["reason"], fps_run.BAD_MINUTES)

    def test_a_one_minute_run_is_allowed(self):
        self.assertTrue(fps_run.run(record(minutes=1))["ok"])

    def test_a_word_duration_is_refused(self):
        self.assertEqual(fps_run.run(record(minutes="ten"))["reason"], fps_run.BAD_MINUTES)


class DigestTests(unittest.TestCase):
    def test_the_same_run_gives_the_same_digest(self):
        self.assertEqual(fps_run.run(record())["digest"], fps_run.run(record())["digest"])

    def test_a_different_driver_changes_the_digest(self):
        self.assertNotEqual(fps_run.run(record())["digest"],
                            fps_run.run(record(driver="551.10"))["digest"])

    def test_a_different_number_changes_the_digest(self):
        self.assertNotEqual(fps_run.run(record())["digest"],
                            fps_run.run(record(avg_fps=70))["digest"])

    def test_the_digest_is_a_sha256(self):
        digest = fps_run.run(record())["digest"]
        self.assertEqual(len(digest), 64)
        int(digest, 16)


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.first = fps_run.run(record())
        self.second = fps_run.run(record(avg_fps=61.0, low_fps=44.0, driver="551.10"))

    def test_a_comparison_reports_the_deltas(self):
        result = fps_run.compare(self.first, self.second)
        self.assertEqual(result["avg_delta"], 2.8)
        self.assertEqual(result["low_delta"], 3.0)

    def test_a_driver_change_is_flagged(self):
        self.assertTrue(fps_run.compare(self.first, self.second)["driver_changed"])

    def test_the_same_driver_is_not_flagged(self):
        result = fps_run.compare(self.first, fps_run.run(record(avg_fps=50)))
        self.assertFalse(result["driver_changed"])

    def test_two_games_cannot_be_compared(self):
        other = fps_run.run(record(game="PUBG", preset="low"))
        self.assertEqual(fps_run.compare(self.first, other)["reason"], fps_run.DIFFERENT_GAME)

    def test_a_different_preset_cannot_be_compared(self):
        other = fps_run.run(record(preset="ultra"))
        self.assertEqual(fps_run.compare(self.first, other)["reason"], fps_run.DIFFERENT_SETTINGS)

    def test_a_different_resolution_cannot_be_compared(self):
        other = fps_run.run(record(resolution="2560x1440"))
        self.assertEqual(fps_run.compare(self.first, other)["reason"], fps_run.DIFFERENT_SETTINGS)

    def test_an_identical_run_has_the_same_digest(self):
        self.assertTrue(fps_run.compare(self.first, fps_run.run(record()))["same_digest"])

    def test_a_refused_run_cannot_be_compared(self):
        refused = fps_run.run(record(measured_on="vm"))
        self.assertFalse(fps_run.compare(self.first, refused)["ok"])

    def test_comparing_needs_two_runs(self):
        with self.assertRaises(ValueError):
            fps_run.compare(self.first, "run")


class LineTests(unittest.TestCase):
    def test_a_run_line_carries_the_numbers(self):
        text = fps_run.line(fps_run.run(record()))
        self.assertIn("58.2", text)
        self.assertIn("1920x1080", text)
        self.assertNotIn("\n", text)

    def test_a_refusal_is_one_line(self):
        text = fps_run.line(fps_run.run(record(measured_on="vm")))
        self.assertIn(fps_run.NOT_BARE_METAL, text)
        self.assertNotIn("\n", text)

    def test_a_comparison_line_shows_the_sign(self):
        first = fps_run.run(record())
        second = fps_run.run(record(avg_fps=50, low_fps=35))
        text = fps_run.line(fps_run.compare(first, second))
        self.assertIn("-", text)
        self.assertNotIn("\n", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            fps_run.line({"game": "Genshin Impact"})


if __name__ == "__main__":
    unittest.main()
