"""What was true last time, so today can be compared with something."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import health_baseline as baseline


def snapshot(services=(), packages=(), low=(), boot="clean", unknown=()):
    return {
        "services": {"state": "ok", "reason": "",
                     "items": [{"name": name, "load": "loaded"} for name in services]},
        "packages": {"state": "ok", "reason": "", "items": list(packages)},
        "disks": {"state": "ok", "reason": "", "mounts": [], "low": list(low)},
        "boot": {"state": "ok", "reason": "", "boot": boot},
        "unknown": list(unknown),
    }


class RememberTests(unittest.TestCase):
    def test_the_failed_units_are_kept(self):
        self.assertEqual(baseline.remember(snapshot(services=["a.service"]))["services"],
                         ["a.service"])

    def test_the_broken_packages_are_kept(self):
        self.assertEqual(baseline.remember(snapshot(packages=["keepassxc"]))["packages"],
                         ["keepassxc"])

    def test_the_low_mounts_are_kept(self):
        self.assertEqual(baseline.remember(snapshot(low=["/"]))["low_mounts"], ["/"])

    def test_the_boot_state_is_kept(self):
        self.assertEqual(baseline.remember(snapshot(boot="failed"))["boot"], "failed")

    def test_an_unreadable_boot_is_not_kept_as_a_value(self):
        picture = snapshot()
        picture["boot"] = {"state": "unknown", "reason": "x", "boot": None}
        self.assertIsNone(baseline.remember(picture)["boot"])

    def test_the_names_are_sorted(self):
        kept = baseline.remember(snapshot(services=["b.service", "a.service"]))
        self.assertEqual(kept["services"], ["a.service", "b.service"])

    def test_a_snapshot_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            baseline.remember(["a.service"])


class NoBaselineTests(unittest.TestCase):
    def test_no_baseline_is_unknown(self):
        self.assertEqual(baseline.compare(None, snapshot())["state"], baseline.UNKNOWN)

    def test_no_baseline_is_never_reported_as_steady(self):
        self.assertNotEqual(baseline.compare(None, snapshot())["line"], baseline.STEADY)

    def test_no_baseline_says_so(self):
        self.assertEqual(baseline.compare(None, snapshot())["reason"], baseline.NO_BASELINE)

    def test_no_baseline_has_no_findings(self):
        answer = baseline.compare(None, snapshot())
        self.assertEqual(answer["new"], [])
        self.assertEqual(answer["gone"], [])


class CompareTests(unittest.TestCase):
    def test_an_identical_machine_is_steady(self):
        kept = baseline.remember(snapshot(services=["a.service"]))
        self.assertEqual(baseline.compare(kept, snapshot(services=["a.service"]))["line"],
                         baseline.STEADY)

    def test_a_new_failed_unit_is_new(self):
        kept = baseline.remember(snapshot())
        answer = baseline.compare(kept, snapshot(services=["a.service"]))
        self.assertEqual(answer["new"][0]["name"], "a.service")

    def test_a_recovered_unit_is_gone(self):
        kept = baseline.remember(snapshot(services=["a.service"]))
        answer = baseline.compare(kept, snapshot())
        self.assertEqual(answer["gone"][0]["name"], "a.service")

    def test_a_new_broken_package_is_new(self):
        kept = baseline.remember(snapshot())
        answer = baseline.compare(kept, snapshot(packages=["keepassxc"]))
        self.assertEqual(answer["new"][0]["kind"], "packages")

    def test_a_new_low_mount_is_new(self):
        kept = baseline.remember(snapshot())
        answer = baseline.compare(kept, snapshot(low=["/var"]))
        self.assertEqual(answer["new"][0]["kind"], "low_mounts")

    def test_the_line_counts_both_sides(self):
        kept = baseline.remember(snapshot(services=["a.service"]))
        answer = baseline.compare(kept, snapshot(services=["b.service"]))
        self.assertIn("1", answer["line"])

    def test_the_same_units_are_listed(self):
        kept = baseline.remember(snapshot(services=["a.service"]))
        answer = baseline.compare(kept, snapshot(services=["a.service"]))
        self.assertEqual(answer["same"], ["a.service"])

    def test_a_gap_today_is_in_the_line(self):
        kept = baseline.remember(snapshot())
        answer = baseline.compare(kept, snapshot(unknown=["disks"]))
        self.assertIn("disks", answer["line"])

    def test_a_gap_today_is_carried(self):
        kept = baseline.remember(snapshot())
        self.assertEqual(baseline.compare(kept, snapshot(unknown=["disks"]))["gaps"], ["disks"])

    def test_a_baseline_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            baseline.compare(["a.service"], snapshot())

    def test_a_bad_name_in_the_baseline_is_refused(self):
        with self.assertRaises(ValueError):
            baseline.compare({"services": [5]}, snapshot())


class LineTests(unittest.TestCase):
    def test_the_line_for_unknown(self):
        self.assertEqual(baseline.describe(baseline.UNKNOWN, [], [], []), baseline.NO_BASELINE)

    def test_the_line_for_steady(self):
        self.assertEqual(baseline.describe(baseline.OK, [], [], []), baseline.STEADY)

    def test_the_line_counts_the_changes(self):
        self.assertIn("2", baseline.describe(baseline.OK, [1, 2], [], []))

    def test_the_line_mentions_the_gaps(self):
        self.assertIn("disks", baseline.describe(baseline.OK, [], [], ["disks"]))

    def test_a_state_that_is_not_known_is_refused(self):
        with self.assertRaises(ValueError):
            baseline.describe("fine", [], [], [])


class SourceTests(unittest.TestCase):
    def test_the_module_writes_nothing(self):
        source = (LIB / "health_baseline.py").read_text(encoding="utf-8")
        for name in ("import os", "open(", "subprocess", "import socket"):
            self.assertNotIn(name, source)


if __name__ == "__main__":
    unittest.main()
