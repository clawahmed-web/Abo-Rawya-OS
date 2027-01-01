"""A still window draws nothing, and a moving one keeps to its frame rate."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import repaint_gate


class Rates(unittest.TestCase):
    def test_the_default_is_sixty(self):
        self.assertEqual(repaint_gate.checked_fps(), 60)

    def test_the_interval_follows_the_rate(self):
        self.assertAlmostEqual(repaint_gate.frame_interval(60), 1 / 60)
        self.assertAlmostEqual(repaint_gate.frame_interval(30), 1 / 30)

    def test_a_rate_outside_the_range_is_refused(self):
        for bad in (0, -5, 1000):
            with self.assertRaises(ValueError):
                repaint_gate.checked_fps(bad)

    def test_a_rate_is_a_whole_number(self):
        with self.assertRaises(ValueError):
            repaint_gate.checked_fps(59.9)


class Drawing(unittest.TestCase):
    def test_a_new_gate_owes_one_frame(self):
        gate = repaint_gate.Gate(60)
        self.assertTrue(gate.due(0.0))

    def test_a_still_window_draws_nothing(self):
        gate = repaint_gate.Gate(60)
        self.assertTrue(gate.due(0.0))
        gate.drew(0.0)
        self.assertFalse(gate.due(1.0))
        self.assertFalse(gate.due(2.0))
        self.assertEqual(gate.frames, 1)

    def test_a_change_owes_a_frame(self):
        gate = repaint_gate.Gate(60)
        gate.due(0.0)
        gate.drew(0.0)
        gate.changed()
        self.assertTrue(gate.due(0.02))

    def test_a_change_waits_for_the_frame_rate(self):
        gate = repaint_gate.Gate(60)
        gate.due(0.0)
        gate.drew(0.0)
        gate.changed()
        self.assertFalse(gate.due(0.010))
        self.assertTrue(gate.due(0.020))

    def test_a_slow_rate_waits_longer(self):
        gate = repaint_gate.Gate(1)
        gate.due(0.0)
        gate.drew(0.0)
        gate.changed()
        self.assertFalse(gate.due(0.5))
        self.assertTrue(gate.due(1.0))

    def test_the_counts_are_kept(self):
        gate = repaint_gate.Gate(60)
        gate.due(0.0)
        gate.drew(0.0)
        gate.due(0.1)
        gate.due(0.2)
        self.assertEqual(gate.frames, 1)
        self.assertEqual(gate.skipped, 2)

    def test_a_clock_reading_is_a_number(self):
        gate = repaint_gate.Gate(60)
        with self.assertRaises(ValueError):
            gate.due("now")
        with self.assertRaises(ValueError):
            gate.drew(None)


if __name__ == "__main__":
    unittest.main()
