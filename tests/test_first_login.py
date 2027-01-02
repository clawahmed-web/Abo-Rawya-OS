"""The first-login entries must not claim success without a verified reply."""
import configparser
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHROOT = ROOT / "config/includes.chroot"
AUTOSTART = CHROOT / "etc/xdg/autostart"
LIB = CHROOT / "usr/lib/abo-rawya"
WALLPAPER = CHROOT / "usr/share/wallpapers/AboRawyaAurora/contents/images/1920x1080.svg"
STATE = Path(".local/state/abo-rawya")


class FirstLoginTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.state = self.home / STATE
        self.state.mkdir(parents=True)
        (self.state / "desktop-defaults.pending").touch()
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.fake("sleep", "exit 0")
        self.calls = self.home / "calls"
        self.env = {**os.environ, "HOME": str(self.home), "PATH": str(self.bin) + ":/usr/bin:/bin",
                    # The default wait is a minute; a test that let it run would spin
                    # for a real minute and tell nobody anything new.
                    "RAWYA_PLASMA_WAIT_SECONDS": "3"}
        self.env.pop("XDG_STATE_HOME", None)

    def fake(self, name, script):
        command = self.bin / name
        command.write_text("#!/bin/sh\n" + script + "\n", encoding="utf-8")
        command.chmod(0o755)

    def fake_bus(self, body):
        self.fake("gdbus", "echo attempt >> \"$HOME/calls\"\n" + body)

    def run_panel(self):
        return subprocess.run(["/bin/sh", str(LIB / "desktop_panel.sh")],
                              env=self.env, capture_output=True, text=True, timeout=5)

    def test_shell_startup_race_retries_then_records_only_verified_success(self):
        self.fake_bus('''
case $(wc -l < "$HOME/calls") in
    1) echo ServiceUnknown >&2; exit 1 ;;
    2) echo "('RAWYA_WAIT',)" ;;
    *) echo "('RAWYA_APPLIED',)" ;;
esac''')
        result = self.run_panel()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.calls.read_text().splitlines()), 3)
        self.assertTrue((self.state / "panel.done").is_file())
        self.assertEqual(self.run_panel().returncode, 0)
        self.assertEqual(len(self.calls.read_text().splitlines()), 3)

    def test_no_service_fails_with_an_explanation_without_marking_done(self):
        self.fake_bus("echo ServiceUnknown >&2; exit 1")
        result = self.run_panel()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No success recorded", result.stderr)
        self.assertIn("plasmashell was not reachable", result.stderr)
        # It keeps trying while plasmashell is missing, and stops at the budget:
        # the count is not fixed, because the wait is what the budget buys.
        self.assertGreaterEqual(len(self.calls.read_text().splitlines()), 2)
        self.assertFalse((self.state / "panel.done").exists())

    def test_zero_exit_with_empty_output_is_not_success(self):
        self.fake_bus('echo "(\'\',)"')
        self.assertNotEqual(self.run_panel().returncode, 0)
        self.assertFalse((self.state / "panel.done").exists())

    def test_nonstandard_panel_error_is_not_success(self):
        self.fake_bus("echo 'Not a single standard bottom panel' >&2; exit 1")
        result = self.run_panel()
        self.assertIn("standard bottom panel", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.calls.read_text().splitlines()), 1)
        self.assertFalse((self.state / "panel.done").exists())

    def test_existing_profile_is_left_untouched(self):
        (self.state / "desktop-defaults.pending").unlink()
        self.fake_bus('echo "(\'RAWYA_APPLIED\',)"')
        self.assertEqual(self.run_panel().returncode, 0)
        self.assertFalse(self.calls.exists())
        self.assertFalse((self.state / "panel.done").exists())

    def test_new_profile_defaults_are_packaged(self):
        self.assertTrue(WALLPAPER.is_file())
        self.assertTrue((CHROOT / "etc/skel" / STATE / "desktop-defaults.pending").is_file())
        self.assertIn("libglib2.0-bin", (ROOT / "config/package-lists/rawya.list.chroot").read_text().splitlines())
        for component in ("wallpaper", "panel", "launcher"):
            config = configparser.ConfigParser(interpolation=None)
            config.read(AUTOSTART / f"abo-rawya-desktop-{component}.desktop", encoding="utf-8")
            entry = config["Desktop Entry"]
            self.assertEqual(entry["Exec"], f"/bin/sh /usr/lib/abo-rawya/desktop_{component}.sh")
            self.assertEqual(entry["OnlyShowIn"], "KDE;")
            self.assertTrue((LIB / f"desktop_{component}.sh").is_file())
