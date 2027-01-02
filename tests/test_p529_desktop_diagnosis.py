"""A capture that gives up must say what the guest had on screen.

The first build that judged the boot screenshot failed with "no painted desktop
in 24 attempts", which is true and tells nobody anything: the guest had already
written its window list to the serial log. These tests hold the budget the
capture is given and the report it leaves behind, so a failed build explains
itself instead of costing another 35-minute round to find out.
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import live_desktop_capture  # noqa: E402

SCRIPT = HERE / "qemu-live-smoke.sh"

SERIAL = """\
RAWYA_GUI_READY session=2 type=wayland
RAWYA_WINDOWS session uid=1000 user=ahmed
RAWYA_WINDOWS [+30s] plasmashell=812
RAWYA_WINDOWS [+30s] env WAYLAND_DISPLAY=wayland-0
RAWYA_WINDOWS [+30s] no DISPLAY: the session is pure Wayland
RAWYA_WINDOWS done
"""


def failure_report(serial_text):
    """Run the script's own failure report against a serial log, and return its output."""
    source = SCRIPT.read_text(encoding="utf-8")
    start = source.index("report_desktop_failure() {")
    end = source.index("\n}\n", start) + 3
    function = source[start:end]
    with tempfile.TemporaryDirectory() as folder:
        evidence = Path(folder)
        (evidence / "serial.log").write_text(serial_text, encoding="utf-8")
        (evidence / "desktop-early.json").write_text('{"width": 1280}\n', encoding="utf-8")
        script = function + '\nreport_desktop_failure "$1"\n'
        return subprocess.run(["bash", "-c", script, "report", str(evidence)],
                              capture_output=True, text=True, timeout=90,
                              env={"PATH": "/usr/bin:/bin", "RAWYA_DUMP_WAIT_SECONDS": "0"})


class TheCaptureHasTimeToSeeADesktop(unittest.TestCase):
    def test_the_budget_is_four_minutes(self):
        budget = live_desktop_capture.ATTEMPTS * live_desktop_capture.INTERVAL_SECONDS
        self.assertGreaterEqual(budget, 240)

    def test_a_slow_guest_is_not_judged_on_the_first_frame(self):
        # A guest that paints on the tenth attempt must still be accepted: the
        # whole point of the budget is that the frame is judged, not counted.
        self.assertGreater(live_desktop_capture.ATTEMPTS, 10)


class AFailedCaptureExplainsItself(unittest.TestCase):
    def test_the_guest_window_list_is_printed(self):
        result = failure_report(SERIAL)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RAWYA_WINDOWS [+30s] plasmashell=812", result.stdout)

    def test_a_wayland_only_session_is_named(self):
        result = failure_report(SERIAL)
        self.assertIn("THE SESSION IS PURE WAYLAND", result.stdout)

    def test_an_x11_session_is_not_called_wayland(self):
        result = failure_report(SERIAL.replace(
            "RAWYA_WINDOWS [+30s] no DISPLAY: the session is pure Wayland",
            "RAWYA_WINDOWS [+30s] xwininfo display=:0"))
        self.assertNotIn("THE SESSION IS PURE WAYLAND", result.stdout)
        self.assertIn("xwininfo display=:0", result.stdout)

    def test_the_early_frame_is_reported_with_the_rest(self):
        result = failure_report(SERIAL)
        self.assertIn('"width": 1280', result.stdout)

    def test_a_serial_log_with_no_dump_still_prints_something(self):
        result = failure_report("RAWYA_GUI_READY session=2 type=x11\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("what the guest reported about its windows", result.stdout)


if __name__ == "__main__":
    unittest.main()
