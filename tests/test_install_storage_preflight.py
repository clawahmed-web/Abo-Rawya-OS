import json
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from install_storage_preflight import (collect_storage_inventory, parse_lsblk_inventory, estimate_install_capacity, compare_storage_snapshots)


def fixture():
    return {
        "blockdevices": [
            {
                "name": "sda", "path": "/dev/sda", "type": "disk",
                "size": 100000000000, "model": "Reference SSD", "tran": "sata",
                "rm": False, "ro": False, "mountpoints": [None],
                "children": [
                    {"name": "sda1", "path": "/dev/sda1", "type": "part",
                     "size": 1000000000, "mountpoints": ["/boot/efi"]},
                    {"name": "sda2", "path": "/dev/sda2", "type": "part",
                     "size": 99000000000, "mountpoints": ["/"]},
                ],
            },
            {
                "name": "sdb", "path": "/dev/sdb", "type": "disk",
                "size": 500000000000, "model": "External SSD", "tran": "usb",
                "rm": True, "ro": False, "mountpoints": [], "children": [],
            },
            {
                "name": "sdc", "path": "/dev/sdc", "type": "disk",
                "size": 32000000000, "model": "Read only", "tran": "usb",
                "rm": True, "ro": True, "mountpoints": [], "children": [],
            },
        ]
    }


class StoragePreflightTests(unittest.TestCase):

    def test_capacity_estimate_distinguishes_threshold_and_protected_devices(self):
        disks = parse_lsblk_inventory(json.dumps(fixture()))
        estimates = estimate_install_capacity(disks, 40000000000, 5000000000)
        by_path = {item["path"]: item for item in estimates}
        self.assertEqual(by_path["/dev/sda"]["status"], "protected-or-ineligible")
        self.assertEqual(by_path["/dev/sdb"]["status"], "raw-capacity-meets-threshold")
        self.assertEqual(by_path["/dev/sdc"]["status"], "protected-or-ineligible")
        self.assertEqual(by_path["/dev/sdb"]["threshold_bytes"], 45000000000)

    def test_capacity_estimate_reports_insufficient_raw_capacity(self):
        disks = parse_lsblk_inventory(json.dumps(fixture()))
        result = estimate_install_capacity(disks, 600000000000, 0)
        external = next(item for item in result if item["path"] == "/dev/sdb")
        self.assertEqual(external["status"], "insufficient-raw-capacity")

    def test_capacity_estimate_rejects_invalid_limits_and_records(self):
        disks = parse_lsblk_inventory(json.dumps(fixture()))
        for required in (0, -1, True, 1.5, "10"):
            with self.assertRaises(ValueError):
                estimate_install_capacity(disks, required)
        for reserve in (-1, True, 1.5, "10"):
            with self.assertRaises(ValueError):
                estimate_install_capacity(disks, 1, reserve)
        with self.assertRaises(ValueError):
            estimate_install_capacity(disks, 2**63 - 1, 1)
        with self.assertRaises(ValueError):
            estimate_install_capacity([{"path": "/dev/sda", "size_bytes": True,
                                        "protected": False, "manual_selection_allowed": True}], 1)

    def test_protects_disk_with_root_or_boot_partition(self):
        disks = parse_lsblk_inventory(json.dumps(fixture()))
        system = next(item for item in disks if item["path"] == "/dev/sda")
        self.assertTrue(system["protected"])
        self.assertFalse(system["manual_selection_allowed"])
        self.assertEqual(system["protected_mounts"], ["/", "/boot/efi"])

    def test_unmounted_removable_disk_can_be_manually_selected(self):
        disks = parse_lsblk_inventory(json.dumps(fixture()))
        external = next(item for item in disks if item["path"] == "/dev/sdb")
        self.assertTrue(external["removable"])
        self.assertFalse(external["protected"])
        self.assertTrue(external["manual_selection_allowed"])

    def test_read_only_disk_is_not_selectable(self):
        disks = parse_lsblk_inventory(json.dumps(fixture()))
        device = next(item for item in disks if item["path"] == "/dev/sdc")
        self.assertTrue(device["protected"])
        self.assertFalse(device["manual_selection_allowed"])

    def test_never_returns_serial_or_unrequested_fields(self):
        data = fixture()
        data["blockdevices"][1]["serial"] = "SECRET-SERIAL"
        result = parse_lsblk_inventory(json.dumps(data))
        self.assertNotIn("serial", result[1])
        self.assertNotIn("SECRET-SERIAL", repr(result))

    def test_rejects_duplicate_keys_and_invalid_envelope(self):
        with self.assertRaises(ValueError):
            parse_lsblk_inventory('{"blockdevices":[],"blockdevices":[]}')
        with self.assertRaises(ValueError):
            parse_lsblk_inventory('{"devices":[]}')

    def test_rejects_bad_paths_sizes_and_flags(self):
        data = fixture()
        data["blockdevices"][0]["path"] = "sda"
        with self.assertRaises(ValueError):
            parse_lsblk_inventory(json.dumps(data))
        data = fixture()
        data["blockdevices"][0]["size"] = True
        with self.assertRaises(ValueError):
            parse_lsblk_inventory(json.dumps(data))
        data = fixture()
        data["blockdevices"][0]["rm"] = 1
        with self.assertRaises(ValueError):
            parse_lsblk_inventory(json.dumps(data))

    def test_enforces_byte_and_limit_bounds(self):
        with self.assertRaises(ValueError):
            parse_lsblk_inventory(json.dumps(fixture()), max_bytes=1)
        for limit in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                parse_lsblk_inventory('{"blockdevices":[]}', max_bytes=limit)

    def test_collect_uses_fixed_read_only_command_and_timeout(self):
        calls = []
        def runner(command, **kwargs):
            calls.append((command, kwargs))
            return SimpleNamespace(stdout=json.dumps(fixture()))
        result = collect_storage_inventory(runner=runner)
        self.assertEqual(len(result), 3)
        command, options = calls[0]
        self.assertEqual(command[:3], ["lsblk", "--json", "--bytes"])
        self.assertNotIn("shell", options)
        self.assertEqual(options["timeout"], 5)
        self.assertTrue(options["check"])
        self.assertNotIn("--output-all", command)

    def test_collect_fails_closed_when_lsblk_unavailable(self):
        def runner(*args, **kwargs):
            raise FileNotFoundError("lsblk")
        with self.assertRaises(RuntimeError):
            collect_storage_inventory(runner=runner)

    def test_rejects_excessive_tree_depth(self):
        node = {"path": "/dev/x", "type": "part", "size": 1, "mountpoints": []}
        for index in range(10):
            node = {"path": "/dev/x", "type": "part", "size": 1,
                    "mountpoints": [], "children": [node]}
        with self.assertRaises(ValueError):
            parse_lsblk_inventory(json.dumps({"blockdevices": [node]}))


    def test_snapshot_comparison_detects_added_removed_and_identity_changes(self):
        baseline = parse_lsblk_inventory(json.dumps(fixture()))
        current = [dict(item) for item in baseline if item["path"] != "/dev/sdc"]
        current[0]["size_bytes"] += 4096
        current.append({
            "path": "/dev/sdd", "size_bytes": 64000000000, "model": "New disk",
            "transport": "usb", "removable": True, "read_only": False,
            "protected": False, "manual_selection_allowed": True,
            "mountpoints": [], "protected_mounts": [], "protection_reasons": [],
        })
        result = compare_storage_snapshots(baseline, current)
        self.assertEqual(result["added"], ["/dev/sdd"])
        self.assertEqual(result["removed"], ["/dev/sdc"])
        self.assertEqual(result["identity_changed"], [
            {"path": "/dev/sda", "changed_fields": ["size_bytes"]}
        ])
        self.assertFalse(result["identity_guarantee"])

    def test_snapshot_comparison_separates_safety_state_from_identity(self):
        baseline = parse_lsblk_inventory(json.dumps(fixture()))
        current = [dict(item) for item in baseline]
        current[1]["read_only"] = True
        current[1]["protected"] = True
        current[1]["manual_selection_allowed"] = False
        result = compare_storage_snapshots(baseline, current)
        self.assertEqual(result["identity_changed"], [])
        self.assertEqual(result["safety_state_changed"], [
            {"path": "/dev/sdb", "changed_fields": [
                "read_only", "protected", "manual_selection_allowed"
            ]}
        ])

    def test_snapshot_comparison_rejects_duplicate_paths_and_malformed_records(self):
        baseline = parse_lsblk_inventory(json.dumps(fixture()))
        duplicate = baseline + [dict(baseline[0])]
        with self.assertRaises(ValueError):
            compare_storage_snapshots(baseline, duplicate)
        invalid = [dict(baseline[1])]
        invalid[0]["size_bytes"] = True
        with self.assertRaises(ValueError):
            compare_storage_snapshots(baseline, invalid)
        invalid = [dict(baseline[1])]
        invalid[0]["removable"] = 1
        with self.assertRaises(ValueError):
            compare_storage_snapshots(baseline, invalid)


if __name__ == "__main__":
    unittest.main()
