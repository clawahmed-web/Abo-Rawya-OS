"""A dual-boot preview must be honest about what it can and cannot see.

Positive cases cover a healthy UEFI disk and a BIOS disk; the negative cases
carry the weight: a mounted, removable or read-only target is blocked, a LUKS or
LVM container makes the free space unknown instead of guessed, and a preview
never reports that it executed anything.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from partition_plan import (collect_layout, describe_dual_boot_plan, parse_layout,
                            plan_dual_boot)


def snapshot(*disks):
    return json.dumps({"blockdevices": list(disks)})


def disk(path="/dev/nvme0n1", size=500 * 1024**3, children=(), rm=False, ro=False):
    return {"name": path.split("/")[-1], "path": path, "type": "disk", "size": size,
            "fstype": None, "mountpoints": [None], "rm": rm, "ro": ro,
            "children": list(children)}


def part(path, size, fstype="ext4", mounts=(), kind="part"):
    return {"name": path.split("/")[-1], "path": path, "type": kind, "size": size,
            "fstype": fstype, "mountpoints": list(mounts) or [None], "rm": False, "ro": False}


ESP = part("/dev/nvme0n1p1", 512 * 1024**2, "vfat")
ROOT = part("/dev/nvme0n1p2", 100 * 1024**3, "ext4", ["/"])


class ParseLayoutTests(unittest.TestCase):
    def test_a_disk_reports_partitions_esp_and_measured_free_space(self):
        layout = parse_layout(snapshot(disk(children=[ESP, ROOT])))
        item = layout["disks"][0]
        self.assertEqual(len(item["partitions"]), 2)
        self.assertTrue(item["efi_system_partition"])
        self.assertEqual(item["free_space_state"], "measured")
        self.assertEqual(item["unallocated_bytes"], 500 * 1024**3 - (512 * 1024**2 + 100 * 1024**3))
        self.assertTrue(item["mounted"])

    def test_a_container_makes_free_space_unknown(self):
        luks = part("/dev/nvme0n1p3", 50 * 1024**3, "crypto_LUKS", kind="crypt")
        layout = parse_layout(snapshot(disk(children=[ESP, luks])))
        item = layout["disks"][0]
        self.assertEqual(item["containers"], ["crypt"])
        self.assertIsNone(item["unallocated_bytes"])
        self.assertEqual(item["free_space_state"], "unknown")
        self.assertIn("crypt", item["free_space_reason"])

    def test_partitions_larger_than_the_disk_are_unknown_not_negative(self):
        big = part("/dev/sda1", 3 * 1024**3)
        layout = parse_layout(snapshot(disk("/dev/sda", 2 * 1024**3, children=[big])))
        self.assertIsNone(layout["disks"][0]["unallocated_bytes"])
        self.assertEqual(layout["disks"][0]["free_space_state"], "unknown")

    def test_malformed_or_oversized_input_is_refused(self):
        for payload in ("", "not json", json.dumps({"blockdevices": "no"}),
                        json.dumps({"blockdevices": [{"path": "sda", "type": "disk", "size": 1}]}),
                        json.dumps({"blockdevices": [{"path": "/dev/sda", "type": "disk", "size": -1}]})):
            with self.assertRaises(ValueError):
                parse_layout(payload)
        with self.assertRaises(ValueError):
            parse_layout(snapshot(disk()), max_bytes=10)

    def test_collect_layout_refuses_a_broken_runner(self):
        class Runner:
            def __call__(self, *args, **kwargs):
                raise OSError("no lsblk")

        with self.assertRaises(RuntimeError):
            collect_layout(Runner())


class PlanPreviewTests(unittest.TestCase):
    def _layout(self, *disks):
        return parse_layout(snapshot(*disks))

    def test_a_healthy_uefi_disk_can_be_planned_but_nothing_is_written(self):
        plan = plan_dual_boot(self._layout(disk(children=[ESP])), "/dev/nvme0n1",
                              20 * 1024**3, uefi=True)
        self.assertEqual(plan["state"], "ok-to-plan")
        self.assertFalse(plan["executes"])
        self.assertEqual(plan["reasons"], [])
        self.assertIn("nothing written", describe_dual_boot_plan(plan))

    def test_a_uefi_install_without_an_esp_is_blocked(self):
        plan = plan_dual_boot(self._layout(disk(children=[])), "/dev/nvme0n1",
                              20 * 1024**3, uefi=True)
        self.assertEqual(plan["state"], "blocked")
        self.assertIn("EFI system partition", " ".join(plan["reasons"]))

    def test_a_bios_install_does_not_require_an_esp(self):
        plan = plan_dual_boot(self._layout(disk(children=[])), "/dev/nvme0n1",
                              20 * 1024**3, uefi=False)
        self.assertEqual(plan["state"], "ok-to-plan")

    def test_a_full_disk_is_blocked_for_space(self):
        plan = plan_dual_boot(self._layout(disk(size=10 * 1024**3, children=[ESP])),
                              "/dev/nvme0n1", 20 * 1024**3, uefi=True)
        self.assertEqual(plan["state"], "blocked")
        self.assertIn("smaller than the required size", " ".join(plan["reasons"]))

    def test_a_mounted_removable_or_read_only_target_is_blocked(self):
        mounted = plan_dual_boot(self._layout(disk(children=[ESP, ROOT])), "/dev/nvme0n1",
                                 1, uefi=True)
        self.assertEqual(mounted["state"], "blocked")
        self.assertIn("mounted", " ".join(mounted["reasons"]))
        removable = plan_dual_boot(self._layout(disk(children=[ESP], rm=True)), "/dev/nvme0n1",
                                   1, uefi=True)
        self.assertIn("removable", " ".join(removable["reasons"]))
        read_only = plan_dual_boot(self._layout(disk(children=[ESP], ro=True)), "/dev/nvme0n1",
                                   1, uefi=True)
        self.assertIn("read-only", " ".join(read_only["reasons"]))

    def test_a_container_makes_the_plan_unknown(self):
        luks = part("/dev/nvme0n1p3", 50 * 1024**3, "crypto_LUKS", kind="crypt")
        plan = plan_dual_boot(self._layout(disk(children=[ESP, luks])), "/dev/nvme0n1",
                              5 * 1024**3, uefi=True)
        self.assertEqual(plan["state"], "unknown")
        self.assertIn("crypt", " ".join(plan["reasons"]))

    def test_an_absent_target_is_unknown(self):
        plan = plan_dual_boot(self._layout(disk()), "/dev/sdz", 1, uefi=True)
        self.assertEqual(plan["state"], "unknown")
        self.assertIn("not in this snapshot", " ".join(plan["reasons"]))

    def test_invalid_arguments_are_refused(self):
        layout = self._layout(disk())
        for kwargs in ({"target": "sda", "required_bytes": 1},
                       {"target": "/dev/sda", "required_bytes": 0},
                       {"target": "/dev/sda", "required_bytes": 1, "uefi": "yes"}):
            with self.assertRaises(ValueError):
                plan_dual_boot(layout, **kwargs)
        with self.assertRaises(ValueError):
            plan_dual_boot({"disks": "no"}, "/dev/sda", 1)

    def test_describe_refuses_a_claim_of_execution(self):
        with self.assertRaises(ValueError):
            describe_dual_boot_plan({"state": "ok-to-plan", "executes": True, "target": "/dev/sda"})
        with self.assertRaises(ValueError):
            describe_dual_boot_plan({"state": "maybe", "executes": False, "target": "/dev/sda"})


if __name__ == "__main__":
    unittest.main()
