"""A desktop default that never applied says which of the four things went wrong.

The live session drew a black background and no panel, and the only thing the log
said was "Plasma did not confirm the default". That sentence cannot be acted on:
it does not say whether plasmashell was missing, whether gdbus refused, whether
Plasma answered with no desktop, or with no panel. And eight seconds was not a
wait, it was a guess - Plasma answers before it draws.

These tests run the real `desktop_apply.sh` against a fake `gdbus`, so every
ending is exercised without a Plasma session: success, a late success, a timeout
that names the empty list, and a refusal that names gdbus.
"""
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"
APPLY = LIB / "desktop_apply.sh"
WORKFLOW = ROOT / ".github/workflows/build-iso.yml"

# A gdbus that answers from a queue: one reply per call, then the last reply
# repeats. It writes how many times it was called so a test can see the retries.
FAKE_GDBUS = """#!/bin/sh
count_file="$FAKE_COUNT"
n=$(cat "$count_file" 2>/dev/null || echo 0)
n=$((n + 1))
echo "$n" > "$count_file"
line=$(sed -n "${n}p" "$FAKE_REPLIES")
[ -n "$line" ] || line=$(tail -1 "$FAKE_REPLIES")
case "$line" in
  APPLIED) echo "('RAWYA_APPLIED',)" ;;
  WAIT) echo "('RAWYA_WAIT',)" ;;
  THREW*) echo "${line#THREW}" ; exit 0 ;;
  *) echo "$line" >&2 ; exit 1 ;;
esac
"""


# The one path the diagnostic step may write, spelled out. Not a pattern, not a
# prefix: the test has to fail on every other way of writing something.
ARTIFACT_WRITE = "tee boot-evidence/diagnostics.txt"


def writes_beyond_the_artifact(body):
    """Every write in the step body that is not exactly ARTIFACT_WRITE.

    The target is compared whole, so `.../diagnostics.txt.bak` is a different
    write, not a longer spelling of the allowed one.
    """
    found = []
    for target in re.findall(r"tee\s+(\S+)", body):
        if target != "boot-evidence/diagnostics.txt":
            found.append("tee " + target)
    rest = re.sub(r"tee\s+boot-evidence/diagnostics\.txt", "", body)
    for writing in ("> ", "cp ", "mv ", "rm ", "install ", "sed -i"):
        if writing in rest:
            found.append(writing)
    return found


class DesktopDefaults(unittest.TestCase):
    def run_apply(self, replies, component="wallpaper", budget="1"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        home = root / "home"
        (home / ".local/state/abo-rawya").mkdir(parents=True)
        (home / ".local/state/abo-rawya/desktop-defaults.pending").write_text("")
        bindir = root / "bin"
        bindir.mkdir()
        gdbus = bindir / "gdbus"
        gdbus.write_text(FAKE_GDBUS)
        gdbus.chmod(gdbus.stat().st_mode | stat.S_IEXEC)
        (root / "replies").write_text("\n".join(replies) + "\n")
        env = {"PATH": "%s:/usr/bin:/bin" % bindir, "HOME": str(home),
               "FAKE_REPLIES": str(root / "replies"),
               "FAKE_COUNT": str(root / "count"),
               "RAWYA_PLASMA_WAIT_SECONDS": budget}
        script = '. %s; apply_plasma_default %s "script"' % (APPLY, component)
        done = subprocess.run(["sh", "-c", script], capture_output=True, text=True,
                              timeout=120, env=env)
        calls = int((root / "count").read_text()) if (root / "count").exists() else 0
        marker = home / (".local/state/abo-rawya/%s.done" % component)
        return done, calls, marker

    def test_a_first_answer_that_applies_is_taken(self):
        done, calls, marker = self.run_apply(["APPLIED"])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(calls, 1)
        self.assertTrue(marker.is_file())
        self.assertIn("applied after", done.stderr)

    def test_a_late_desktop_is_waited_for_instead_of_given_up_on(self):
        # This is the session that produced the black desktop: Plasma answers, and
        # the desktop appears a few seconds later.
        done, calls, marker = self.run_apply(["WAIT", "WAIT", "APPLIED"], budget="30")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(calls, 3)
        self.assertTrue(marker.is_file())

    def test_a_timeout_says_the_desktop_was_the_empty_one(self):
        done, calls, _ = self.run_apply(["WAIT"], component="wallpaper", budget="2")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("desktops() was empty", done.stderr)
        self.assertIn("gave up after", done.stderr)

    def test_a_timeout_on_the_panel_says_panels_was_empty(self):
        done, _, _ = self.run_apply(["WAIT"], component="panel", budget="2")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("panels() was empty", done.stderr)

    def test_a_missing_plasmashell_is_named(self):
        done, _, _ = self.run_apply(
            ["Error: GDBus.Error:org.freedesktop.DBus.Error.ServiceUnknown: nope"],
            budget="2")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("plasmashell was not reachable", done.stderr)

    def test_a_refusing_gdbus_is_named(self):
        done, calls, _ = self.run_apply(["Error: something else entirely"], budget="2")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(calls, 1, "a refusal that is not about waiting must not be retried")
        self.assertIn("gdbus refused", done.stderr)

    def test_a_script_that_throws_is_named(self):
        done, calls, _ = self.run_apply(["THREWError: Not a single standard bottom panel"],
                                        component="panel", budget="2")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(calls, 1)
        self.assertIn("the script threw", done.stderr)

    def test_the_default_wait_is_a_minute(self):
        source = APPLY.read_text(encoding="utf-8")
        self.assertIn('RAWYA_PLASMA_WAIT_SECONDS="${RAWYA_PLASMA_WAIT_SECONDS:-60}"', source)


class TheBuildPrintsTheGuestLog(unittest.TestCase):
    def test_the_diagnostic_step_reads_the_serial_log(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("Read the desktop out of the guest's own log", workflow)
        step = workflow.split("Read the desktop out of the guest's own log", 1)[1]
        self.assertIn("boot-evidence/serial.log", step)
        self.assertIn("plasmashell", step)
        self.assertIn("Abo Rawya (wallpaper|panel|launcher)", step)

    def test_the_diagnostic_step_cannot_change_the_result(self):
        workflow = WORKFLOW.read_text(encoding="utf-8")
        step = workflow.split("Read the desktop out of the guest's own log", 1)[1]
        head = step.split("\n        run: |", 1)[0]
        self.assertIn("if: always()", head)
        self.assertIn("continue-on-error: true", head)

    def test_the_step_writes_no_session_file(self):
        # The one write it is allowed: its own output, saved on the runner as an
        # artifact so the guest's answer can be read without another build. That is
        # the runner's disk, not the guest's, and not a session or autostart file.
        workflow = WORKFLOW.read_text(encoding="utf-8")
        step = workflow.split("Read the desktop out of the guest's own log", 1)[1].split("- name:", 1)[0]
        body = step.split("\n        run: |", 1)[1] if "\n        run: |" in step else ""
        self.assertEqual(writes_beyond_the_artifact(body), [],
                         "the step may only save its own output: %s" % body)
        self.assertIn(ARTIFACT_WRITE, step)

    def test_the_exception_is_that_one_path_and_nothing_else(self):
        # If the exception were a pattern, a prefix or a wildcard, it would stop
        # being a guard: any new write under the folder would pass.
        self.assertEqual(writes_beyond_the_artifact(ARTIFACT_WRITE), [])
        for body in ("tee boot-evidence/other.txt",
                     "tee boot-evidence/diagnostics.txt.bak",
                     "tee boot-evidence/*",
                     "tee -a boot-evidence/diagnostics.txt extra",
                     "> boot-evidence/serial.log",
                     "cp x boot-evidence/diagnostics.txt"):
            self.assertTrue(writes_beyond_the_artifact(body),
                            "this must still be refused: %s" % body)


if __name__ == "__main__":
    unittest.main()
