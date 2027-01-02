"""A unit that says "dead" has not answered whether it ever started.

Build #53 listed every Abo Rawya autostart unit as `loaded inactive dead`, in the
same list as at-spi and gnome-keyring, and said nothing about whether any of them
had run. "Dead" is also what a unit that finished cleanly looks like, so the state
alone cannot tell the two apart.

A timestamp can. first-boot is the reference: its window is known to appear on this
image, so its unit is what "it ran" looks like here - and if first-boot's own
timestamp is empty too, then the units are not a measure of anything and the fault
is in the autostart path itself, not in the three scripts.

Also here: the ksplash question was asked of the wrong journal. A user unit is not
in the system journal's `-u` namespace, so `-u plasma-ksplash` answered "No
entries" about a unit that had failed.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DUMP = ROOT / "config/includes.chroot/usr/local/libexec/rawya-window-dump"

FAKE_JOURNALCTL = """#!/bin/sh
case "$*" in
  *--user-unit*plasma-ksplash*)
    echo 'Jan 02 15:02:10 host plasma-ksplash[900]: Could not find the theme'
    echo 'Jan 02 15:02:11 host systemd[1]: plasma-ksplash.service: Failed with result exit-code.' ;;
  *_UID=1000*)
    echo 'Jan 02 15:02:12 host plasma-plasmashell[1234]: starting autostart entries'
    echo 'Jan 02 15:02:13 host plasma-plasmashell[1234]: autostart done' ;;
  *) echo 'unexpected journalctl call' >&2; exit 1 ;;
esac
"""

FAKE_SYSTEMCTL = """#!/bin/sh
case "$*" in
  *desktop-wallpaper*) echo 'ExecMainStartTimestamp=' ; echo 'ExecMainStatus=0'; echo 'Result=success' ;;
  *desktop-panel*)     echo 'ExecMainStartTimestamp=' ; echo 'ExecMainStatus=0'; echo 'Result=success' ;;
  *desktop-launcher*)  echo 'ExecMainStartTimestamp=' ; echo 'ExecMainStatus=0'; echo 'Result=success' ;;
  *first-boot*)        echo 'ExecMainStartTimestamp=Sat 2027-01-02 15:04:11 EET'; echo 'ExecMainStatus=0'; echo 'Result=success' ;;
  *) exit 1 ;;
esac
"""


def dump_function(name):
    text = DUMP.read_text(encoding="utf-8")
    start = text.index("%s() {" % name)
    end = text.index("\n}\n", start) + len("\n}\n")
    return text[start:end]


class TheUnitsAreAskedWhenTheyStarted(unittest.TestCase):
    def run_read(self):
        with tempfile.TemporaryDirectory() as folder:
            bin_dir = Path(folder) / "bin"
            bin_dir.mkdir()
            for name, body in (("journalctl", FAKE_JOURNALCTL), ("systemctl", FAKE_SYSTEMCTL)):
                path = bin_dir / name
                path.write_text(body)
                path.chmod(0o755)
            script = ("uid=1000\nuser=user\nuser_env() { \"$@\"; }\n"
                      + dump_function("journal_read"))
            run = subprocess.run(
                ["bash", "-c", "set -u\n%s\njournal_read" % script],
                capture_output=True, text=True,
                env={"PATH": "%s:/usr/bin:/bin" % bin_dir})
        self.assertEqual(run.returncode, 0, run.stderr)
        return [line for line in run.stdout.splitlines() if line.startswith("RAWYA_READ")]

    def test_each_unit_reports_its_start_time_and_its_result(self):
        ran = [line for line in self.run_read() if line.startswith("RAWYA_READ ran ")]
        self.assertEqual(len(ran), 4, ran)
        by_name = {line.split()[2]: line for line in ran}
        self.assertEqual(set(by_name), {"desktop-wallpaper", "desktop-panel",
                                        "desktop-launcher", "first-boot"})
        for line in ran:
            # The status and the result travel with the timestamp: "dead" alone
            # does not separate a clean finish from a failure.
            self.assertIn("ExecMainStatus=", line)
            self.assertIn("Result=", line)

    def test_the_reference_unit_is_asked_too(self):
        ran = [line for line in self.run_read() if line.startswith("RAWYA_READ ran ")]
        reference = [line for line in ran if "first-boot" in line][0]
        self.assertIn("15:04:11", reference,
                      "first-boot is the known-good case, so its time has to be visible")
        empty = [line for line in ran if "desktop-wallpaper" in line][0]
        self.assertNotIn("15:04:11", empty)

    def test_ksplash_is_asked_of_the_users_own_journal(self):
        ksplash = [line for line in self.run_read() if line.startswith("RAWYA_READ ksplash")]
        self.assertTrue(ksplash)
        self.assertTrue(any("Failed with result" in line for line in ksplash), ksplash)

    def test_the_autostart_traces_are_counted(self):
        traces = [line for line in self.run_read() if "autostart_traces" in line]
        self.assertEqual(len(traces), 1, traces)
        self.assertIn("autostart_traces 2", traces[0])


class NothingElseChanged(unittest.TestCase):
    def test_the_ksplash_query_uses_the_user_journal(self):
        text = DUMP.read_text(encoding="utf-8")
        self.assertIn("journalctl --user-unit plasma-ksplash", text)
        # The old, wrong form must be gone: it answered "No entries" about a unit
        # that had failed.
        self.assertNotIn("journalctl -b --no-pager -u plasma-ksplash", text)

    def test_the_units_are_named_the_way_systemd_names_them(self):
        text = DUMP.read_text(encoding="utf-8")
        self.assertIn('unit="app-abo-rawya-${component}@autostart.service"', text)

    def test_the_read_still_writes_nothing(self):
        block = dump_function("journal_read")
        cleaned = block.replace("2>/dev/null", "").replace("2>&1", "")
        for forbidden in ("rm ", "mv ", "mkdir", "touch", "tee ", ">", "systemctl start",
                          "systemctl enable", "systemctl restart"):
            self.assertNotIn(forbidden, cleaned,
                             "the read must not change anything: %s" % forbidden)


if __name__ == "__main__":
    unittest.main()
