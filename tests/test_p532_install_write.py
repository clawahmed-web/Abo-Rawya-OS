"""The write is commands first and a process second, and only after the guard agrees.

Nothing in these tests touches a disk: `install_write` imports no process library,
the commands are plain argv lists, and the runner is a fake that records what it
was asked to run. That is the whole point of the module - the day the installer
runs it for real, the only difference is which runner it passes.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import disk_write_guard  # noqa: E402
import install_write  # noqa: E402

NVME = "/dev/nvme0n1"
SATA = "/dev/sda"

APPROVED = {"action": disk_write_guard.PARTITION, "device": NVME, "chosen_device": NVME,
            "system_disk": False, "other_system": False,
            "words": disk_write_guard.PHRASES[disk_write_guard.PARTITION]}


class Answer:
    def __init__(self, returncode=0, stderr="", stdout=""):
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = stdout


class Recorder:
    """A runner that records argv and answers with a scripted result per call."""

    def __init__(self, results=None):
        self.calls = []
        self.results = list(results or [])

    def __call__(self, argv):
        self.calls.append(argv)
        if self.results:
            return self.results.pop(0)
        return Answer(0)


class ThePlanIsReadableBeforeItRuns(unittest.TestCase):
    def test_an_approved_partition_lays_out_boot_then_system(self):
        planned = install_write.plan(APPROVED)
        self.assertTrue(planned["allowed"])
        argv = [step["argv"] for step in planned["steps"]]
        self.assertEqual(argv[0], ["sgdisk", "--zap-all", NVME])
        self.assertEqual(argv[1][:2], ["sgdisk", "--new=1:0:+512M"])
        self.assertIn("--typecode=1:ef00", argv[1])
        self.assertEqual(argv[2][:2], ["sgdisk", "--new=2:0:0"])
        self.assertEqual(argv[3], ["partprobe", NVME])
        self.assertEqual(argv[4][0:2], ["mkfs.fat", "-F32"])
        self.assertEqual(argv[4][-1], NVME + "p1")
        self.assertEqual(argv[5][0:2], ["mkfs.ext4", "-F"])
        self.assertEqual(argv[5][-1], NVME + "p2")

    def test_a_sata_disk_is_named_without_the_p(self):
        planned = install_write.plan({**APPROVED, "device": SATA, "chosen_device": SATA})
        argv = [step["argv"] for step in planned["steps"]]
        self.assertEqual(argv[4][-1], SATA + "1")
        self.assertEqual(argv[5][-1], SATA + "2")

    def test_every_step_says_why_it_is_there(self):
        planned = install_write.plan(APPROVED)
        for step in planned["steps"]:
            self.assertTrue(step["why"].strip())

    def test_a_wipe_is_one_signature_removal(self):
        planned = install_write.plan({"action": disk_write_guard.WIPE, "device": NVME,
                                      "chosen_device": NVME, "system_disk": False,
                                      "other_system": False,
                                      "words": disk_write_guard.PHRASES[disk_write_guard.WIPE]})
        self.assertEqual([s["argv"] for s in planned["steps"]],
                         [["wipefs", "-a", NVME]])

    def test_a_format_is_one_filesystem(self):
        planned = install_write.plan({"action": disk_write_guard.FORMAT, "device": NVME,
                                      "chosen_device": NVME, "system_disk": False,
                                      "other_system": False,
                                      "words": disk_write_guard.PHRASES[disk_write_guard.FORMAT]})
        self.assertEqual([s["argv"] for s in planned["steps"]],
                         [["mkfs.ext4", "-F", "-L", "rawya-root", NVME]])

    def test_describe_prints_the_commands_with_their_reason(self):
        lines = install_write.describe(install_write.plan(APPROVED))
        self.assertEqual(len(lines), 6)
        self.assertTrue(lines[0].startswith("sgdisk --zap-all /dev/nvme0n1"))
        self.assertIn("#", lines[0])

    def test_a_refused_write_has_no_steps_and_says_why(self):
        planned = install_write.plan({**APPROVED, "system_disk": True})
        self.assertFalse(planned["allowed"])
        self.assertEqual(planned["steps"], [])
        self.assertEqual(planned["reason"], disk_write_guard.SYSTEM_DISK)

    def test_the_wrong_words_leave_no_steps(self):
        planned = install_write.plan({**APPROVED, "words": "yes"})
        self.assertFalse(planned["allowed"])
        self.assertEqual(planned["steps"], [])


class NothingRunsWithoutAnAllowedPlan(unittest.TestCase):
    def test_a_plan_the_guard_refused_cannot_be_run(self):
        refused = install_write.plan({**APPROVED, "chosen_device": SATA})
        runner = Recorder()
        with self.assertRaises(ValueError):
            install_write.execute(refused, runner)
        self.assertEqual(runner.calls, [])

    def test_a_hand_built_plan_cannot_be_run(self):
        runner = Recorder()
        with self.assertRaises(ValueError):
            install_write.execute({"allowed": True, "steps": []}, runner)
        with self.assertRaises(ValueError):
            install_write.execute({"steps": [{"argv": ["rm", "-rf", "/"], "why": "x"}]}, runner)
        self.assertEqual(runner.calls, [])

    def test_every_step_runs_in_order(self):
        planned = install_write.plan(APPROVED)
        runner = Recorder()
        result = install_write.execute(planned, runner)
        self.assertTrue(result["ok"])
        self.assertIsNone(result["failed"])
        self.assertEqual([call[0] for call in runner.calls],
                         ["sgdisk", "sgdisk", "sgdisk", "partprobe", "mkfs.fat", "mkfs.ext4"])

    def test_a_failing_step_stops_the_run_and_is_reported(self):
        planned = install_write.plan(APPROVED)
        runner = Recorder([Answer(0), Answer(0), Answer(0),
                           Answer(1, stderr="partprobe: no such device")])
        result = install_write.execute(planned, runner)
        self.assertFalse(result["ok"])
        self.assertEqual(len(runner.calls), 4, "the run must stop at the failing step")
        self.assertEqual(result["failed"]["argv"], ["partprobe", NVME])
        self.assertIn("no such device", result["failed"]["output"])

    def test_the_run_reports_what_each_step_answered(self):
        planned = install_write.plan(APPROVED)
        result = install_write.execute(planned, Recorder())
        self.assertEqual([step["returncode"] for step in result["ran"]], [0] * 6)


class TheModuleCannotStartAProcessByItself(unittest.TestCase):
    def test_it_imports_no_process_library(self):
        source = (LIB / "install_write.py").read_text(encoding="utf-8")
        for forbidden in ("import subprocess", "os.system", "os.popen", "shutil.which"):
            self.assertNotIn(forbidden, source)

    def test_no_step_is_a_shell_string(self):
        # A single string handed to a shell is how a device path becomes a command.
        for request in (APPROVED,
                        {**APPROVED, "action": disk_write_guard.WIPE,
                         "words": disk_write_guard.PHRASES[disk_write_guard.WIPE]}):
            for step in install_write.plan(request)["steps"]:
                self.assertIsInstance(step["argv"], list)
                for part in step["argv"]:
                    self.assertIsInstance(part, str)
                    for shell in ("&&", ";", "|", "$(", "`"):
                        self.assertNotIn(shell, part)


if __name__ == "__main__":
    unittest.main()
