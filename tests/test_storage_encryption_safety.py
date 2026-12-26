"""A disk carrying a live system must never look safe to install onto.

The inventory is advisory, but the advice is the dangerous part: a disk whose
LUKS, LVM or swap layer is in use is still in use. These fixtures cover the
nested shapes real machines have.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

from install_storage_preflight import parse_lsblk_inventory  # noqa: E402


def node(path, kind, size=1_000_000, children=None, mounts=None, **extra):
    entry = {"path": path, "type": kind, "size": size}
    if children is not None:
        entry["children"] = children
    if mounts is not None:
        entry["mountpoints"] = mounts
    entry.update(extra)
    return entry


def inventory(*devices):
    return json.dumps({"blockdevices": list(devices)})


class NestedStorageSafetyTests(unittest.TestCase):
    def test_a_disk_behind_lvm_with_root_mounted_is_protected(self):
        payload = inventory(node("/dev/sda", "disk", children=[
            node("/dev/sda2", "part", children=[
                node("/dev/mapper/vg-root", "lvm", mounts=["/"])])]))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertTrue(disk["protected"])
        self.assertEqual(disk["protected_mounts"], ["/"])
        self.assertFalse(disk["manual_selection_allowed"])

    def test_a_disk_behind_luks_with_home_mounted_is_protected(self):
        payload = inventory(node("/dev/nvme0n1", "disk", children=[
            node("/dev/nvme0n1p3", "part", children=[
                node("/dev/mapper/cryptroot", "crypt", mounts=["/home"])])]))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertTrue(disk["protected"])
        self.assertFalse(disk["manual_selection_allowed"])

    def test_a_disk_with_only_swap_in_use_is_protected(self):
        payload = inventory(node("/dev/sdb", "disk", children=[
            node("/dev/sdb1", "part", mounts=["[SWAP]"])]))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertTrue(disk["protected"])
        self.assertFalse(disk["manual_selection_allowed"])

    def test_a_disk_with_a_deeply_nested_mount_is_protected(self):
        payload = inventory(node("/dev/sdc", "disk", children=[
            node("/dev/sdc1", "part", children=[
                node("/dev/md0", "raid1", children=[
                    node("/dev/mapper/vg-data", "lvm", mounts=["/srv"])])])]))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertTrue(disk["protected"])
        self.assertIn("/srv", disk["mountpoints"])

    def test_an_empty_mountpoint_string_is_treated_as_in_use(self):
        # Conservative on purpose: anything that is not clearly unmounted is protected.
        payload = inventory(node("/dev/sdd", "disk", children=[
            node("/dev/sdd1", "part", mounts=[""])]))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertTrue(disk["protected"])
        self.assertFalse(disk["manual_selection_allowed"])

    def test_a_clean_unmounted_disk_is_the_only_selectable_shape(self):
        payload = inventory(node("/dev/sde", "disk", children=[
            node("/dev/sde1", "part", mounts=[])],
            rm=True, tran="usb", model="Stick"))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertFalse(disk["protected"])
        self.assertTrue(disk["manual_selection_allowed"])
        self.assertEqual(disk["protection_reasons"], [])

    def test_mountpoints_that_are_not_a_list_are_refused(self):
        payload = inventory(node("/dev/sdf", "disk", children=[
            node("/dev/sdf1", "part", mounts="/")]))
        with self.assertRaises(ValueError):
            parse_lsblk_inventory(payload)

    def test_a_disk_holding_a_read_only_medium_is_not_selectable(self):
        payload = inventory(node("/dev/sr0", "disk", ro=True, tran="sata"))
        disk = parse_lsblk_inventory(payload)[0]
        self.assertTrue(disk["protected"])
        self.assertFalse(disk["manual_selection_allowed"])


if __name__ == "__main__":
    unittest.main()
