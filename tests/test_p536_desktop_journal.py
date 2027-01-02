"""The desktop defaults' own words come back out of the journal.

The wallpaper, panel and launcher scripts write to stderr, and an autostart
process's stderr lands in the journal. A headless boot only shows the console, so
two very different endings - "Plasma answered and had no desktop, so I waited" and
"gdbus refused at once" - both looked like nothing at all. Build #51 proved it: the
enrollment file was there, three gdbus calls were in flight at +30s, and the log
said not one word about either.

So the guest reads the last line each component wrote, and the workflow saves what
it read as a file as well as printing it.
"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DUMP = ROOT / "config/includes.chroot/usr/local/libexec/rawya-window-dump"
WORKFLOW = ROOT / ".github/workflows/build-iso.yml"

FAKE_JOURNAL = """#!/bin/sh
cat <<'LINES'
Jan 02 13:47:02 user desktop_wallpaper.sh[1801]: Abo Rawya wallpaper: failed after 12s: the script threw: (false,)
Jan 02 13:47:14 user desktop_wallpaper.sh[1801]: Abo Rawya wallpaper: Plasma answered but had no a desktop (desktops() was empty)
Jan 02 13:47:31 user desktop_wallpaper.sh[1801]: Abo Rawya wallpaper: applied after 29s.
Jan 02 13:47:05 user desktop_panel.sh[1802]: Abo Rawya panel: no enrollment file at /home/user/.local/state/abo-rawya/desktop-defaults.pending; profile left alone.
Jan 02 13:47:20 user desktop_panel.sh[1802]: Abo Rawya panel: failed after 15s: gdbus refused: ServiceUnknown
LINES
"""


def dump_function(name):
    """The shell function as it is written in the dump, so the test runs the real one."""
    text = DUMP.read_text(encoding="utf-8")
    start = text.index("%s() {" % name)
    end = text.index("\n}\n", start) + len("\n}\n")
    return text[start:end]


class TheJournalIsRead(unittest.TestCase):
    def test_the_last_line_of_each_component_is_the_one_that_is_printed(self):
        with tempfile.TemporaryDirectory() as folder:
            bin_dir = Path(folder) / "bin"
            bin_dir.mkdir()
            journal = bin_dir / "journalctl"
            journal.write_text(FAKE_JOURNAL)
            journal.chmod(0o755)
            script = dump_function("desktop_journal")
            run = subprocess.run(
                ["bash", "-c", "set -u\n%s\ndesktop_journal" % script],
                capture_output=True, text=True,
                env={"PATH": "%s:/usr/bin:/bin" % bin_dir})
        self.assertEqual(run.returncode, 0, run.stderr)
        lines = [line for line in run.stdout.splitlines() if line.startswith("RAWYA_JOURNAL")]
        self.assertEqual(len(lines), 3, "one line per component: %r" % lines)
        by_component = {}
        for line in lines:
            _, component, rest = line.split(" ", 2)
            by_component[component] = rest
        # The last thing the wallpaper said was that it applied - not its earlier
        # failure. A grep that keeps the first line would report the wrong ending.
        self.assertIn("applied after 29s", by_component["wallpaper"])
        self.assertIn("gdbus refused", by_component["panel"])
        # Silence is reported as silence, so it cannot be read as success.
        self.assertIn("no line", by_component["launcher"])

    def test_the_dump_asks_for_the_last_line_not_the_first(self):
        text = DUMP.read_text(encoding="utf-8")
        block = dump_function("desktop_journal")
        self.assertIn("| tail -1", block)
        self.assertIn("Abo Rawya $component", block)
        self.assertIn("RAWYA_JOURNAL", block)
        self.assertIn("desktop_journal\n", text, "the function must actually be called")


class TheUserBusIsNamed(unittest.TestCase):
    def test_the_dump_gives_systemctl_the_user_bus(self):
        text = DUMP.read_text(encoding="utf-8")
        self.assertIn('XDG_RUNTIME_DIR="/run/user/$uid"', text)
        self.assertIn('DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus"', text)
        # Both systemctl --user calls must go through it, or one of them still
        # answers "Failed to connect to user scope bus".
        for line in text.splitlines():
            if "systemctl --user" in line and not line.lstrip().startswith("#"):
                self.assertIn("user_env systemctl --user", line,
                              "every user unit check must carry the bus: %s" % line)


class TheWorkflowSavesWhatItRead(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_the_diagnostic_step_prints_the_journal_lines(self):
        self.assertIn("grep 'RAWYA_JOURNAL'", self.text)

    def test_the_diagnostic_output_is_also_a_file(self):
        self.assertIn("tee boot-evidence/diagnostics.txt", self.text)

    def test_the_diagnostic_stays_read_only(self):
        start = self.text.index("Read the desktop out of the guest's own log")
        end = self.text.index("Convert captures to PNG")
        step = self.text[start:end]
        self.assertIn("continue-on-error: true", step)
        self.assertIn("if: always()", step)
        for forbidden in ("rm ", "mv ", "truncate", "> boot-evidence/serial.log",
                          "qemu-system", "systemctl", "chmod"):
            self.assertNotIn(forbidden, step,
                             "the diagnostic must only read: %s" % forbidden)

    def test_the_evidence_upload_still_takes_the_folder(self):
        self.assertIn("path: boot-evidence/", self.text)


if __name__ == "__main__":
    unittest.main()
