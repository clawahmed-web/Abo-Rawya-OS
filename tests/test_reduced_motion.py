"""Reduced motion has to reach every moving surface, not only the mascot.

The default stays exactly as it was: with the preference off, everything moves.
These tests pin both halves of that promise.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import playground  # noqa: E402
import preferences  # noqa: E402

app = QApplication.instance() or QApplication([])


class ReducedMotionTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self._previous = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._dir.name
        self.addCleanup(self._restore)

    def _restore(self):
        if self._previous is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._previous

    def test_the_default_still_animates(self):
        self.assertFalse(preferences.load()["reduced_motion"])
        scene = playground.Playground()
        self.addCleanup(scene.close)
        self.assertTrue(scene.timer.isActive())
        before = (scene.state.x, scene.state.y)
        for _ in range(5):
            scene.tick()
        self.assertNotEqual(before, (scene.state.x, scene.state.y))

    def test_reduced_motion_never_starts_the_timer(self):
        preferences.save(dict(reduced_motion=True))
        scene = playground.Playground()
        self.addCleanup(scene.close)
        self.assertFalse(scene.timer.isActive())
        self.assertFalse(scene.grab().isNull())

    def test_turning_it_on_while_the_scene_runs_freezes_it(self):
        scene = playground.Playground()
        self.addCleanup(scene.close)
        self.assertTrue(scene.timer.isActive())
        preferences.save(dict(reduced_motion=True))
        scene.tick()
        self.assertFalse(scene.timer.isActive())
        frozen = (scene.state.x, scene.state.y)
        scene.tick()
        self.assertEqual(frozen, (scene.state.x, scene.state.y))

    def test_turning_it_off_again_restores_motion(self):
        preferences.save(dict(reduced_motion=True))
        scene = playground.Playground()
        self.addCleanup(scene.close)
        preferences.save(dict(reduced_motion=False))
        scene.timer.start(40)
        before = (scene.state.x, scene.state.y)
        scene.tick()
        self.assertNotEqual(before, (scene.state.x, scene.state.y))

    def test_the_mascot_studio_preview_stays_still(self):
        from mascot_studio import MascotStudio
        preferences.save(dict(reduced_motion=True))
        studio = MascotStudio()
        self.addCleanup(studio.close)
        self.assertFalse(studio.preview.start_motion())
        self.assertIsNone(studio.preview.started)

    def test_the_mascot_studio_preview_moves_when_allowed(self):
        from mascot_studio import MascotStudio
        preferences.save(dict(reduced_motion=False))
        studio = MascotStudio()
        self.addCleanup(studio.close)
        self.assertTrue(studio.preview.start_motion())
        studio.preview.stop_motion()


if __name__ == "__main__":
    unittest.main()
