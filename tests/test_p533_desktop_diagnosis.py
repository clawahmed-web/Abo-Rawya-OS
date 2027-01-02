"""A desktop default that does nothing says so, and the session names itself.

The live session printed no line at all from the wallpaper, panel or launcher
scripts: not "applied", not "gave up", not "waiting". A silent early exit is
indistinguishable from a script that never ran, which is why the next question -
did the enrollment file reach the live user? - could not be answered at all.

So the early exits speak, and the guest reports who its session user is, where
its home is, and whether the enrollment file is there.
"""
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"
DUMP = ROOT / "config/includes.chroot/usr/local/libexec/rawya-window-dump"
APPLY = LIB / "desktop_apply.sh"
WORKFLOW = ROOT / ".github/workflows/build-iso.yml"

FAKE_GDBUS = """#!/bin/sh
echo "('RAWYA_APPLIED',)"
"""


def run_apply(enrol=True, done=False):
    folder = tempfile.TemporaryDirectory()
    home = Path(folder.name) / "home"
    state = home / ".local/state/abo-rawya"
    state.mkdir(parents=True)
    if enrol:
        (state / "desktop-defaults.pending").write_text("")
    if done:
        (state / "panel.done").write_text("")
    bindir = Path(folder.name) / "bin"
    bindir.mkdir()
    gdbus = bindir / "gdbus"
    gdbus.write_text(FAKE_GDBUS)
    gdbus.chmod(gdbus.stat().st_mode | stat.S_IEXEC)
    env = {"PATH": "%s:/usr/bin:/bin" % bindir, "HOME": str(home),
           "RAWYA_PLASMA_WAIT_SECONDS": "1"}
    script = '. %s; apply_plasma_default panel "script"' % APPLY
    done_run = subprocess.run(["sh", "-c", script], capture_output=True, text=True,
                              timeout=60, env=env)
    folder.cleanup()
    return done_run


class ASilentExitIsNowAReason(unittest.TestCase):
    def test_no_enrollment_file_says_so(self):
        result = run_apply(enrol=False)
        self.assertEqual(result.returncode, 0)
        self.assertIn("no enrollment file", result.stderr)
        self.assertIn("profile left alone", result.stderr)

    def test_an_already_done_default_says_so(self):
        result = run_apply(done=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("already done", result.stderr)

    def test_an_enrolled_profile_still_applies(self):
        result = run_apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("applied after", result.stderr)

    def test_the_early_exit_changes_nothing_else(self):
        # Diagnosis only: an unenrolled profile is still left alone, and no marker
        # is written for it.
        source = APPLY.read_text(encoding="utf-8")
        self.assertIn("return 0", source.split("no enrollment file", 1)[1][:200])


class TheGuestNamesItsSession(unittest.TestCase):
    def test_the_dump_reports_the_user_home_and_enrollment(self):
        source = DUMP.read_text(encoding="utf-8")
        self.assertIn("RAWYA_HOME user=", source)
        self.assertIn('RAWYA_HOME id=$(id -u', source)
        self.assertIn("RAWYA_HOME home=", source)
        self.assertIn("RAWYA_HOME ls ", source)
        self.assertIn("RAWYA_HOME failed ", source)

    def test_the_dump_is_still_valid_bash(self):
        done = subprocess.run(["bash", "-n", str(DUMP)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_it_reads_nothing_from_the_user(self):
        # It lists the session and its state directory; it does not open the files.
        source = DUMP.read_text(encoding="utf-8")
        for reading in ("cat /home", "grep -r /home", "find /home", "tar "):
            self.assertNotIn(reading, source)


class TheBuildPrintsThem(unittest.TestCase):
    def test_the_log_step_prints_the_home_block(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("grep 'RAWYA_HOME'", workflow)

    def test_the_log_step_still_cannot_change_the_result(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        step = workflow.split("Read the desktop out of the guest's own log", 1)[1]
        head = step.split("\n        run: |", 1)[0]
        self.assertIn("if: always()", head)
        self.assertIn("continue-on-error: true", head)


if __name__ == "__main__":
    unittest.main()
