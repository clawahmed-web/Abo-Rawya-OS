"""A plan that touches the owner's disk must say so before it touches it."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import dualboot_plan

GB = 1024 ** 3


def disk(device="/dev/sda", free=60 * GB, boots_windows=True, removable=False,
         partitions=None, size=512 * GB):
    if partitions is None:
        partitions = [{"device": device + "3", "mount": "C:", "fs": "ntfs",
                       "size_bytes": size - 10 * GB, "free_bytes": free}]
    return {"device": device, "size_bytes": size, "boots_windows": boots_windows,
            "removable": removable, "partitions": partitions}


class ReadingTests(unittest.TestCase):
    def test_no_disk_is_no_plan(self):
        record = dualboot_plan.plan([], {})
        self.assertFalse(record["ok"])

    def test_no_disk_says_why(self):
        self.assertEqual(dualboot_plan.plan([], {})["reason"], dualboot_plan.NO_DISKS)

    def test_a_disk_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            dualboot_plan.plan(["/dev/sda"])

    def test_a_disk_without_a_device_is_refused(self):
        with self.assertRaises(ValueError):
            dualboot_plan.plan([{"size_bytes": GB}])

    def test_a_partition_without_a_device_is_refused(self):
        with self.assertRaises(ValueError):
            dualboot_plan.plan([disk(partitions=[{"free_bytes": GB}])])

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            dualboot_plan.plan([disk()], needed_bytes=-1)

    def test_a_disk_list_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            dualboot_plan.plan("/dev/sda")

    def test_a_context_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            dualboot_plan.plan([disk()], ["efi"])


class ChoiceTests(unittest.TestCase):
    def test_the_windows_disk_needs_an_explicit_choice(self):
        record = dualboot_plan.plan([disk()], {})
        self.assertFalse(record["ok"])

    def test_the_windows_disk_says_why(self):
        self.assertEqual(dualboot_plan.plan([disk()], {})["reason"], dualboot_plan.NEEDS_CHOICE)

    def test_an_explicit_choice_gets_a_plan(self):
        self.assertTrue(dualboot_plan.plan([disk()], {}, owner_acknowledged=True)["ok"])

    def test_a_disk_that_does_not_boot_windows_needs_no_choice(self):
        self.assertTrue(dualboot_plan.plan([disk(boots_windows=False)], {})["ok"])

    def test_bitlocker_refuses_before_anything_else(self):
        record = dualboot_plan.plan([disk()], {"bitlocker": True}, owner_acknowledged=True)
        self.assertFalse(record["ok"])

    def test_bitlocker_says_why(self):
        record = dualboot_plan.plan([disk()], {"bitlocker": True}, owner_acknowledged=True)
        self.assertEqual(record["reason"], dualboot_plan.BITLOCKER)


class SpaceTests(unittest.TestCase):
    def test_too_little_room_is_refused(self):
        record = dualboot_plan.plan([disk(free=5 * GB)], {}, owner_acknowledged=True)
        self.assertFalse(record["ok"])

    def test_too_little_room_says_why(self):
        record = dualboot_plan.plan([disk(free=5 * GB)], {}, owner_acknowledged=True)
        self.assertEqual(record["reason"], dualboot_plan.NOT_ENOUGH)

    def test_the_refusal_names_the_shortfall(self):
        record = dualboot_plan.plan([disk(free=5 * GB)], {}, owner_acknowledged=True)
        self.assertTrue(record["warnings"])

    def test_the_roomiest_disk_is_chosen(self):
        small = disk(device="/dev/sda", free=30 * GB, boots_windows=False)
        big = disk(device="/dev/sdb", free=300 * GB, boots_windows=False)
        self.assertEqual(dualboot_plan.plan([small, big], {})["target"], "/dev/sdb")

    def test_the_plan_keeps_the_room_it_found(self):
        record = dualboot_plan.plan([disk(free=60 * GB)], {}, owner_acknowledged=True)
        self.assertEqual(record["free_bytes"], 60 * GB)


class PlanTests(unittest.TestCase):
    def test_a_plan_says_what_it_would_do(self):
        record = dualboot_plan.plan([disk()], {}, owner_acknowledged=True)
        self.assertTrue(record["steps"])

    def test_a_plan_says_how_much_it_would_shrink(self):
        record = dualboot_plan.plan([disk()], {}, owner_acknowledged=True)
        self.assertIn("24", record["steps"][0])

    def test_a_plan_carries_a_risk(self):
        record = dualboot_plan.plan([disk()], {}, owner_acknowledged=True)
        self.assertTrue(record["risks"])

    def test_a_removable_disk_is_flagged(self):
        record = dualboot_plan.plan([disk(removable=True, boots_windows=False)], {})
        self.assertTrue(record["warnings"])

    def test_uefi_without_an_efi_partition_is_flagged(self):
        record = dualboot_plan.plan([disk(boots_windows=False)], {"efi": True})
        self.assertTrue(any("EFI" in w for w in record["warnings"]))

    def test_uefi_with_an_efi_partition_is_not_flagged(self):
        parts = [{"device": "/dev/sda1", "mount": "/boot/efi", "fs": "vfat",
                  "size_bytes": GB, "free_bytes": GB},
                 {"device": "/dev/sda2", "mount": "", "fs": "ext4",
                  "size_bytes": 400 * GB, "free_bytes": 100 * GB}]
        record = dualboot_plan.plan([disk(partitions=parts, boots_windows=False)], {"efi": True})
        self.assertFalse(any("EFI" in w for w in record["warnings"]))

    def test_secure_boot_is_flagged(self):
        record = dualboot_plan.plan([disk(boots_windows=False)], {"secure_boot": True})
        self.assertTrue(any("Secure Boot" in w for w in record["warnings"]))


class LineTests(unittest.TestCase):
    def test_a_ready_plan_has_a_line(self):
        record = dualboot_plan.plan([disk()], {}, owner_acknowledged=True)
        self.assertIn("/dev/sda", dualboot_plan.line(record))

    def test_a_refusal_has_a_line(self):
        record = dualboot_plan.plan([], {})
        self.assertIn(dualboot_plan.NO_DISKS, dualboot_plan.line(record))

    def test_a_line_needs_a_record(self):
        with self.assertRaises(ValueError):
            dualboot_plan.line({"target": "/dev/sda"})


if __name__ == "__main__":
    unittest.main()
