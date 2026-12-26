"""Preferences must never be lost, half-written or silently reset.

A user who loses their settings does not report a bug: they just find their
desktop changed. These tests hold the file to the promise that saving is safe.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import preferences  # noqa: E402


class PreferenceSafetyTests(unittest.TestCase):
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

    def test_a_damaged_file_never_becomes_a_silent_reset(self):
        path = preferences.config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        for damaged in ('{"mascot_size": 120', "", "not json at all", "[]", "null"):
            with self.subTest(content=damaged):
                path.write_text(damaged, encoding="utf-8")
                loaded = preferences.load()
                self.assertEqual(loaded["mascot_size"], preferences.DEFAULTS["mascot_size"])
                self.assertEqual(loaded["theme"], preferences.DEFAULTS["theme"])

    def test_saving_one_setting_keeps_the_others(self):
        preferences.save(dict(mascot_size=140, favorites=["Files", "Browser"], theme="arcade"))
        preferences.save(dict(reduced_motion=True))
        loaded = preferences.load()
        self.assertTrue(loaded["reduced_motion"])
        self.assertEqual(loaded["mascot_size"], 140)
        self.assertEqual(loaded["favorites"], ["Files", "Browser"])
        self.assertEqual(loaded["theme"], "arcade")

    def test_a_failed_write_leaves_the_previous_file_intact(self):
        preferences.save(dict(mascot_size=132))
        before = preferences.config_path().read_text(encoding="utf-8")
        with mock.patch.object(preferences, "_replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                preferences.save(dict(mascot_size=200))
        self.assertEqual(preferences.config_path().read_text(encoding="utf-8"), before)
        self.assertEqual(preferences.load()["mascot_size"], 132)

    def test_separate_processes_build_on_each_others_settings(self):
        # Each window is its own process, so a save must merge with what is on
        # disk rather than with what that process happened to load first.
        script = (
            "import sys;sys.path.insert(0,{lib!r});import preferences;"
            "preferences.save({{{key!r}: {value!r}}})"
        )
        widths = (30, 40, 60, 75)
        written = {}
        for index in range(6):
            key, value = ("mascot_size", 100 + index) if index % 2 else ("home_width", widths[index // 2])
            written[key] = value
            code = script.format(lib=str(LIB), key=key, value=value)
            done = subprocess.run([sys.executable, "-c", code], env=dict(os.environ),
                                  capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr[-400:])
        loaded = preferences.load()
        for key, value in written.items():
            self.assertEqual(loaded[key], value, f"{key} was lost across processes")

    def test_a_busy_lock_reports_rather_than_corrupting(self):
        import fcntl
        path = preferences.config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        preferences.save(dict(mascot_size=133))
        before = path.read_text(encoding="utf-8")
        with open(str(path) + ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with mock.patch.object(preferences, "_locked", side_effect=BlockingIOError("busy")):
                with self.assertRaises(BlockingIOError):
                    preferences.save(dict(mascot_size=200))
        self.assertEqual(path.read_text(encoding="utf-8"), before)

    def test_the_file_is_valid_json_after_every_save(self):
        for size in (100, 120, 140, 160):
            preferences.save(dict(mascot_size=size))
            raw = preferences.config_path().read_text(encoding="utf-8")
            self.assertEqual(json.loads(raw)["mascot_size"], size)

    def test_no_temporary_file_is_left_behind(self):
        preferences.save(dict(mascot_size=111))
        leftovers = [p.name for p in preferences.config_path().parent.iterdir()
                     if p.name.startswith(".prefs") or p.name.endswith(".tmp")]
        self.assertEqual(leftovers, [])


if __name__ == "__main__":
    unittest.main()
