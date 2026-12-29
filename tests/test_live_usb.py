"""A live stick is planned on paper before anything touches the device."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import live_usb

STICK = {
    "iso": "/workspace/release/abo-rawya.iso",
    "device": "/dev/sdb",
    "removable": True,
    "size_mib": 30500,
    "iso_mib": 2400,
}


def stick(**changes):
    request = dict(STICK)
    request.update(changes)
    return request


class IsoTests(unittest.TestCase):
    def test_a_missing_iso_is_refused(self):
        self.assertEqual(live_usb.plan(stick(iso=None))["reason"], live_usb.NO_ISO)

    def test_a_blank_iso_is_refused(self):
        self.assertEqual(live_usb.plan(stick(iso="  "))["reason"], live_usb.NO_ISO)

    def test_a_relative_iso_is_refused(self):
        self.assertEqual(live_usb.plan(stick(iso="release/abo.iso"))["reason"], live_usb.BAD_ISO)

    def test_a_non_iso_file_is_refused(self):
        self.assertEqual(live_usb.plan(stick(iso="/workspace/release/abo.img"))["reason"], live_usb.BAD_ISO)

    def test_traversal_in_the_iso_path_is_refused(self):
        self.assertEqual(live_usb.plan(stick(iso="/workspace/../etc/abo.iso"))["reason"], live_usb.BAD_ISO)

    def test_an_iso_path_is_normalised(self):
        self.assertEqual(live_usb.plan(stick(iso="/workspace//release/abo.iso"))["iso"],
                         "/workspace/release/abo.iso")


class DeviceTests(unittest.TestCase):
    def test_a_missing_device_is_refused(self):
        self.assertEqual(live_usb.plan(stick(device=None))["reason"], live_usb.NO_DEVICE)

    def test_a_plain_path_is_not_a_device(self):
        self.assertEqual(live_usb.plan(stick(device="/home/me/stick"))["reason"], live_usb.BAD_DEVICE)

    def test_the_null_device_is_refused(self):
        self.assertEqual(live_usb.plan(stick(device="/dev/null"))["reason"], live_usb.BAD_DEVICE)

    def test_an_internal_disk_is_refused(self):
        self.assertEqual(live_usb.plan(stick(removable=False))["reason"], live_usb.NOT_REMOVABLE)

    def test_a_missing_removable_flag_is_refused(self):
        request = stick()
        del request["removable"]
        self.assertEqual(live_usb.plan(request)["reason"], live_usb.NOT_REMOVABLE)

    def test_a_mounted_device_is_refused(self):
        self.assertEqual(live_usb.plan(stick(mounted=True))["reason"], live_usb.MOUNTED)

    def test_an_unmounted_device_is_accepted(self):
        self.assertTrue(live_usb.plan(stick(mounted=False))["ok"])


class SizeTests(unittest.TestCase):
    def test_a_missing_stick_size_is_refused(self):
        self.assertEqual(live_usb.plan(stick(size_mib=None))["reason"], live_usb.NO_SIZE)

    def test_a_zero_stick_size_is_refused(self):
        self.assertEqual(live_usb.plan(stick(size_mib=0))["reason"], live_usb.NO_SIZE)

    def test_a_missing_iso_size_is_refused(self):
        self.assertEqual(live_usb.plan(stick(iso_mib=None))["reason"], live_usb.NO_ISO_SIZE)

    def test_a_stick_smaller_than_the_image_is_refused(self):
        self.assertEqual(live_usb.plan(stick(size_mib=2000))["reason"], live_usb.TOO_SMALL)

    def test_a_stick_with_no_room_for_persistence_is_refused(self):
        self.assertEqual(live_usb.plan(stick(size_mib=2400 + 8 + 900))["reason"], live_usb.TOO_SMALL)

    def test_the_rest_of_the_stick_is_the_default_persistence(self):
        self.assertEqual(live_usb.plan(stick())["persist_mib"], 30500 - 2400 - 8)

    def test_a_smaller_persistence_is_accepted(self):
        self.assertEqual(live_usb.plan(stick(persist_mib=4096))["persist_mib"], 4096)

    def test_a_persistence_under_one_gigabyte_is_refused(self):
        self.assertEqual(live_usb.plan(stick(persist_mib=512))["reason"], live_usb.BAD_PERSIST)

    def test_a_persistence_larger_than_the_free_space_is_refused(self):
        self.assertEqual(live_usb.plan(stick(persist_mib=99999))["reason"], live_usb.TOO_SMALL)


class LabelTests(unittest.TestCase):
    def test_the_default_label_is_persistence(self):
        self.assertEqual(live_usb.plan(stick())["label"], "persistence")

    def test_a_label_with_a_space_is_refused(self):
        self.assertEqual(live_usb.plan(stick(label="my persistence"))["reason"], live_usb.BAD_LABEL)

    def test_a_label_over_sixteen_characters_is_refused(self):
        self.assertEqual(live_usb.plan(stick(label="p" * 17))["reason"], live_usb.BAD_LABEL)

    def test_a_short_label_is_accepted(self):
        self.assertEqual(live_usb.plan(stick(label="abo-persist"))["label"], "abo-persist")

    def test_a_missing_filesystem_is_ext4(self):
        self.assertEqual(live_usb.plan(stick())["filesystem"], "ext4")

    def test_another_filesystem_is_refused(self):
        self.assertEqual(live_usb.plan(stick(filesystem="vfat"))["reason"], live_usb.BAD_FS)

    def test_ext3_is_accepted(self):
        self.assertEqual(live_usb.plan(stick(filesystem="ext3"))["filesystem"], "ext3")


class StepTests(unittest.TestCase):
    def setUp(self):
        self.result = live_usb.plan(stick())
        self.commands = live_usb.steps(self.result)

    def test_the_image_is_written_first(self):
        self.assertEqual(self.commands[0][0], "dd")
        self.assertIn("of=/dev/sdb", self.commands[0])
        self.assertIn("conv=fsync", self.commands[0])

    def test_the_write_is_flushed_before_partitioning(self):
        self.assertEqual(self.commands[1], ["sync"])

    def test_the_persistent_area_starts_after_the_image(self):
        parted = [c for c in self.commands if c[0] == "parted"][0]
        self.assertEqual(parted[5], "2408MiB")
        self.assertEqual(parted[6], "%dMiB" % (2408 + 30500 - 2400 - 8))

    def test_the_persistent_area_is_formatted_with_its_label(self):
        mkfs = [c for c in self.commands if c[0].startswith("mkfs.")][0]
        self.assertIn("-L", mkfs)
        self.assertIn("persistence", mkfs)
        self.assertEqual(mkfs[-1], "/dev/sdb3")

    def test_the_persistence_conf_is_written_while_mounted(self):
        conf = [c for c in self.commands if c[0] == "sh"][0]
        self.assertIn("persistence.conf", conf[2])
        self.assertIn("/ union", conf[2])

    def test_nothing_is_left_mounted(self):
        self.assertEqual(self.commands[-1], ["umount", "/mnt"])

    def test_a_refused_plan_has_no_steps(self):
        self.assertEqual(live_usb.steps(live_usb.plan(stick(removable=False))), [])

    def test_steps_need_a_plan(self):
        with self.assertRaises(ValueError):
            live_usb.steps({"device": "/dev/sdb"})


class LineTests(unittest.TestCase):
    def test_a_refusal_is_one_line(self):
        text = live_usb.line(live_usb.plan(stick(removable=False)))
        self.assertIn(live_usb.NOT_REMOVABLE, text)
        self.assertNotIn("\n", text)

    def test_a_plan_is_one_line_with_sizes(self):
        text = live_usb.line(live_usb.plan(stick()))
        self.assertIn("/dev/sdb", text)
        self.assertIn("2400", text)
        self.assertNotIn("\n", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            live_usb.line({"device": "/dev/sdb"})


if __name__ == "__main__":
    unittest.main()
