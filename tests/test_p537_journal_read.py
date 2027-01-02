"""A silent script and an unread journal are not the same thing.

Build #52 printed three lines saying the journal had nothing from the wallpaper,
the panel or the launcher. That is the answer to one question and the opposite
answer to another: either the three scripts never ran, or the journal was never
read. The console cannot tell those apart, so the read now reports what it saw.

The fourth line is the one failing unit in the Plasma stack: ksplash. It failed in
the same boot the wallpaper did not appear, and its own log says why it did.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DUMP = ROOT / "config/includes.chroot/usr/local/libexec/rawya-window-dump"
WORKFLOW = ROOT / ".github/workflows/build-iso.yml"

FAKE_JOURNAL = """#!/bin/sh
case "$*" in
  *plasma-ksplash*) echo 'Jan 02 15:02:10 host systemd[1]: plasma-ksplash.service: Failed with result exit-code.' ;;
  *) printf 'line one\\nAbo Rawya wallpaper: applied after 9s.\\nline three\\nAbo Rawya panel: waiting.\\n' ;;
esac
"""

FAKE_SYSTEMCTL = """#!/bin/sh
echo 'app-org.kde.abo\\x2drawya\\x2ddesktop\\x2dwallpaper@autostart.service loaded active running'
echo 'plasma-plasmashell.service loaded active running KDE Plasma Workspace'
"""


def dump_function(name):
    text = DUMP.read_text(encoding="utf-8")
    start = text.index("%s() {" % name)
    end = text.index("\n}\n", start) + len("\n}\n")
    return text[start:end]


class TheReadReportsWhatItSaw(unittest.TestCase):
    def run_read(self):
        with tempfile.TemporaryDirectory() as folder:
            bin_dir = Path(folder) / "bin"
            bin_dir.mkdir()
            for name, body in (("journalctl", FAKE_JOURNAL), ("systemctl", FAKE_SYSTEMCTL)):
                path = bin_dir / name
                path.write_text(body)
                path.chmod(0o755)
            # The bus wrapper is stubbed here: p536 already proves it carries the
            # two variables, and what this test is about is what the read reports.
            script = ("uid=1000\nuser=user\nuser_env() { \"$@\"; }\n"
                      + dump_function("journal_read"))
            run = subprocess.run(
                ["bash", "-c", "set -u\n%s\njournal_read" % script],
                capture_output=True, text=True,
                env={"PATH": "%s:/usr/bin:/bin" % bin_dir})
        self.assertEqual(run.returncode, 0, run.stderr)
        return [line for line in run.stdout.splitlines() if line.startswith("RAWYA_READ")]

    def test_the_journal_line_count_is_printed(self):
        lines = self.run_read()
        counted = [line for line in lines if line.startswith("RAWYA_READ journal")]
        self.assertEqual(len(counted), 1, lines)
        # Four lines, two of them ours: the count is the proof the read worked.
        self.assertIn("lines=4", counted[0])
        self.assertIn("abo_rawya_lines=2", counted[0])

    def test_the_autostart_units_are_listed(self):
        lines = self.run_read()
        units = [line for line in lines if line.startswith("RAWYA_READ unit ")]
        self.assertTrue(units, lines)
        self.assertTrue(any("autostart" in line for line in units), units)
        self.assertTrue(any("units_end" in line for line in lines),
                        "the block has to end with a marker, so an empty list is visible")

    def test_the_failing_unit_has_its_own_log(self):
        lines = self.run_read()
        ksplash = [line for line in lines if line.startswith("RAWYA_READ ksplash")]
        self.assertTrue(ksplash, lines)
        self.assertTrue(any("Failed with result" in line for line in ksplash), ksplash)


class TheReadChangesNothingElse(unittest.TestCase):
    def test_the_read_is_one_call_and_reads_only(self):
        text = DUMP.read_text(encoding="utf-8")
        self.assertIn("journal_read\n", text, "the function must be called")
        block = dump_function("journal_read")
        # 2>/dev/null and 2>&1 move the read's own noise around; neither is a
        # write, and the second is how a command's answer is captured at all.
        cleaned = block.replace("2>/dev/null", "").replace("2>&1", "")
        for forbidden in ("rm ", "mv ", "mkdir", "touch", "tee ", ">"):
            self.assertNotIn(forbidden, cleaned,
                             "the read must not write anything: %s" % forbidden)
        for forbidden in ("rm ", "mv ", "mkdir", "touch", "tee "):
            self.assertNotIn(forbidden, block,
                             "the read must not write anything: %s" % forbidden)

    def test_the_workflow_prints_the_read_and_the_folder_listing(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn("grep 'RAWYA_READ'", text)
        self.assertIn("ls -la boot-evidence", text)

    def test_the_folder_listing_is_inside_the_same_group(self):
        # Main's condition: one tee, one group. A second command outside it would
        # be a new write step, not a read.
        text = WORKFLOW.read_text(encoding="utf-8")
        step = text.split("Read the desktop out of the guest's own log", 1)[1].split("- name:", 1)[0]
        body = step.split("\n        run: |", 1)[1]
        self.assertEqual(body.count("tee "), 1, body)
        self.assertLess(body.index("ls -la boot-evidence"), body.index("tee boot-evidence/diagnostics.txt"))


if __name__ == "__main__":
    unittest.main()
