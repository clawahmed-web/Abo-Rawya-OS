"""The companion's movement has to stay small, alive and bounded.

The pose layer is pure arithmetic, so it can be pinned without a screen: a
behaviour that moves more than the body can take looks broken, and a behaviour
that moves nothing looks dead.
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import liveness  # noqa: E402

MODES = ("idle", "walk", "hop", "look", "celebrate", "eat")
SAMPLES = [i * 0.05 for i in range(200)]


def spread(mode):
    poses = [liveness.pose(t, mode=mode) for t in SAMPLES]
    lean = max(p[0] for p in poses) - min(p[0] for p in poses)
    dx = max(p[3] for p in poses) - min(p[3] for p in poses)
    dy = max(p[4] for p in poses) - min(p[4] for p in poses)
    sy = max(p[2] for p in poses) - min(p[2] for p in poses)
    return lean, dx, dy, sy


class LivenessTests(unittest.TestCase):
    def test_every_mode_stays_within_what_the_body_can_take(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                lean, dx, dy, sy = spread(mode)
                self.assertLess(lean, 30, "the lean would look broken")
                self.assertLess(dx, 20, "the body would slide out of its box")
                self.assertLess(dy, 25, "the body would leave the ground")
                self.assertLess(sy, 0.35, "the squash would be extreme")

    def test_every_mode_actually_moves(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                lean, dx, dy, sy = spread(mode)
                self.assertGreater(lean + dx + dy + sy, 0.5, f"{mode} is motionless")

    def test_the_active_modes_move_more_than_standing_still(self):
        idle = spread("idle")
        for mode in ("walk", "hop", "look", "celebrate"):
            with self.subTest(mode=mode):
                self.assertGreater(spread(mode)[0] + spread(mode)[2], idle[0] + idle[2],
                                   f"{mode} should read as more active than idle")

    def test_sleeping_is_calmer_than_standing(self):
        awake = spread("idle")
        asleep_lean = max(abs(liveness.pose(t, mode="idle", sleeping=True)[0]) for t in SAMPLES)
        awake_lean = max(abs(liveness.pose(t, mode="idle")[0]) for t in SAMPLES)
        self.assertLess(asleep_lean, awake_lean)
        self.assertGreater(awake[3], 0)

    def test_the_pose_is_continuous(self):
        for mode in MODES:
            previous = liveness.pose(0, mode=mode)
            for t in SAMPLES:
                current = liveness.pose(t, mode=mode)
                for before, after in zip(previous, current):
                    self.assertLess(abs(after - before), 5.0,
                                    f"{mode} jumps at t={t:.2f}")
                previous = current

    def test_walking_flag_and_mode_agree(self):
        self.assertEqual(liveness.pose(1.3, walking=True), liveness.pose(1.3, mode="walk"))

    def test_no_value_is_ever_not_a_number(self):
        for mode in MODES:
            for t in SAMPLES:
                for value in liveness.pose(t, mode=mode, sleeping=(t > 5), alert=(t > 7)):
                    self.assertTrue(math.isfinite(value))


if __name__ == "__main__":
    unittest.main()
