"""Telling a real fault from noise, from one honest snapshot."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import fault_detector as detect

GIB = 1024 ** 3


def snapshot(services=(), packages=(), mounts=None, boot="clean", unknown=None,
             complete=True, recovered=()):
    return {
        "services": {"state": "ok", "reason": "", "items": [{"name": n, "load": "loaded"} for n in services]},
        "packages": {"state": "ok", "reason": "", "items": list(packages)},
        "boot": {"state": "ok", "reason": "", "boot": boot},
        "disks": {"state": "ok", "reason": "", "mounts": mounts if mounts is not None else
                  [{"mount": "/", "free_bytes": 50 * GIB, "low": False}],
                  "low": []},
        "unknown": list(unknown or []),
        "complete": complete,
        "recovered": list(recovered),
    }


class QuietTests(unittest.TestCase):
    def test_a_healthy_machine_is_quiet(self):
        self.assertEqual(detect.detect(snapshot())["verdict"], detect.QUIET)

    def test_quiet_has_no_faults(self):
        self.assertEqual(detect.detect(snapshot())["faults"], [])

    def test_the_quiet_line_says_so(self):
        self.assertIn("مفيش عطل", detect.detect(snapshot())["line"])


class ServiceTests(unittest.TestCase):
    def test_a_failed_service_is_a_fault(self):
        answer = detect.detect(snapshot(services=["engine.service"]))
        self.assertEqual(answer["verdict"], detect.FAULT)

    def test_the_failed_service_is_named(self):
        answer = detect.detect(snapshot(services=["engine.service"]))
        self.assertEqual(answer["faults"][0]["component"], "engine.service")

    def test_a_recovered_service_is_noise(self):
        answer = detect.detect(snapshot(services=["engine.service"], recovered=["engine.service"]))
        self.assertEqual(answer["verdict"], detect.QUIET)

    def test_the_noise_is_still_reported(self):
        answer = detect.detect(snapshot(services=["engine.service"], recovered=["engine.service"]))
        self.assertEqual(len(answer["noise"]), 1)

    def test_two_failed_services_are_two_faults(self):
        answer = detect.detect(snapshot(services=["a.service", "b.service"]))
        self.assertEqual(len(answer["faults"]), 2)

    def test_an_unreadable_service_list_is_not_a_fault(self):
        picture = snapshot()
        picture["services"] = {"state": "unknown", "reason": "no systemctl", "items": []}
        self.assertEqual(detect.detect(picture)["faults"], [])


class PackageTests(unittest.TestCase):
    def test_a_broken_package_is_a_fault(self):
        answer = detect.detect(snapshot(packages=["keepassxc"]))
        self.assertEqual(answer["verdict"], detect.FAULT)

    def test_the_broken_package_is_named(self):
        answer = detect.detect(snapshot(packages=["keepassxc"]))
        self.assertEqual(answer["faults"][0]["component"], "keepassxc")

    def test_an_empty_package_name_is_skipped(self):
        self.assertEqual(detect.detect(snapshot(packages=[""]))["faults"], [])


class DiskTests(unittest.TestCase):
    def test_a_disk_under_the_floor_is_a_fault(self):
        mounts = [{"mount": "/", "free_bytes": GIB, "low": True}]
        self.assertEqual(detect.detect(snapshot(mounts=mounts))["verdict"], detect.FAULT)

    def test_a_disk_between_the_lines_is_noise(self):
        mounts = [{"mount": "/", "free_bytes": 3 * GIB, "low": False}]
        answer = detect.detect(snapshot(mounts=mounts))
        self.assertEqual(answer["verdict"], detect.QUIET)
        self.assertEqual(len(answer["noise"]), 1)

    def test_a_roomy_disk_is_neither(self):
        mounts = [{"mount": "/", "free_bytes": 50 * GIB, "low": False}]
        answer = detect.detect(snapshot(mounts=mounts))
        self.assertEqual(answer["noise"], [])

    def test_the_mount_is_named_in_the_fault(self):
        mounts = [{"mount": "/var", "free_bytes": GIB, "low": True}]
        self.assertEqual(detect.detect(snapshot(mounts=mounts))["faults"][0]["component"], "/var")


class BootTests(unittest.TestCase):
    def test_a_failed_boot_is_a_fault(self):
        self.assertEqual(detect.detect(snapshot(boot="failed"))["verdict"], detect.FAULT)

    def test_an_unclear_boot_is_not_a_fault(self):
        self.assertEqual(detect.detect(snapshot(boot="unclear"))["verdict"], detect.QUIET)

    def test_a_clean_boot_is_not_a_fault(self):
        self.assertEqual(detect.detect(snapshot(boot="clean"))["faults"], [])


class GapTests(unittest.TestCase):
    def test_a_missing_source_is_a_gap_not_a_fault(self):
        answer = detect.detect(snapshot(unknown=["disks"], complete=False))
        self.assertEqual(answer["faults"], [])
        self.assertEqual(len(answer["gaps"]), 1)

    def test_a_missing_source_makes_the_verdict_unknown(self):
        self.assertEqual(detect.detect(snapshot(unknown=["disks"], complete=False))["verdict"],
                         detect.UNKNOWN)

    def test_a_fault_wins_over_a_gap(self):
        answer = detect.detect(snapshot(packages=["keepassxc"], unknown=["disks"], complete=False))
        self.assertEqual(answer["verdict"], detect.FAULT)

    def test_the_unknown_line_counts_the_gaps(self):
        answer = detect.detect(snapshot(unknown=["disks"], complete=False))
        self.assertIn("1", answer["line"])


class RefusalTests(unittest.TestCase):
    def test_a_snapshot_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            detect.detect([{"services": {}}])

    def test_a_verdict_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            detect.describe("fine", [], [], [])

    def test_the_floor_is_two_gigabytes(self):
        self.assertEqual(detect.DISK_FLOOR_BYTES, 2 * GIB)


class SourceTests(unittest.TestCase):
    def test_the_module_repairs_nothing(self):
        source = (LIB / "fault_detector.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "open(", "import socket", "systemctl"):
            self.assertNotIn(name, source)


if __name__ == "__main__":
    unittest.main()
