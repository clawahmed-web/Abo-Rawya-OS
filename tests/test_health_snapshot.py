"""What the machine looks like right now, read once and kept honest."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import health_snapshot as snap

SERVICES = """  UNIT                       LOAD   ACTIVE SUB    DESCRIPTION
  aburawy-engine.service     loaded failed failed the engine
  ssh.service                loaded active running OpenSSH
0 loaded units listed.
"""

DPKG = """The following packages have been unpacked but not yet configured.
  keepassxc:amd64
"""

DF = """Filesystem     1B-blocks      Used Available Use% Mounted on
/dev/nvme0n1p2 500000000000 400000000000 100000000000  80% /
/dev/nvme0n1p1    500000000     1000000   499000000   1% /boot
"""


class ServicesTests(unittest.TestCase):
    def test_a_failed_unit_is_found(self):
        found = snap.failed_services(SERVICES)
        self.assertEqual([item["name"] for item in found["items"]], ["aburawy-engine.service"])

    def test_a_running_unit_is_not_failed(self):
        found = snap.failed_services(SERVICES)
        self.assertNotIn("ssh.service", [item["name"] for item in found["items"]])

    def test_the_state_is_ok_when_it_was_read(self):
        self.assertEqual(snap.failed_services(SERVICES)["state"], snap.OK)

    def test_nothing_failed_is_an_empty_list_not_unknown(self):
        answer = snap.failed_services("0 loaded units listed.\n")
        self.assertEqual(answer["state"], snap.OK)
        self.assertEqual(answer["items"], [])

    def test_a_source_that_was_not_read_is_unknown(self):
        self.assertEqual(snap.failed_services(None)["state"], snap.UNKNOWN)

    def test_unknown_carries_a_reason(self):
        self.assertTrue(snap.failed_services(None)["reason"])

    def test_bytes_are_decoded(self):
        found = snap.failed_services(SERVICES.encode("utf-8"))
        self.assertEqual(len(found["items"]), 1)

    def test_a_duplicate_unit_is_listed_once(self):
        doubled = SERVICES + "  aburawy-engine.service loaded failed failed again\n"
        self.assertEqual(len(snap.failed_services(doubled)["items"]), 1)

    def test_garbage_is_not_text_and_is_refused(self):
        with self.assertRaises(ValueError):
            snap.failed_services(5)


class PackagesTests(unittest.TestCase):
    def test_a_broken_package_is_found(self):
        self.assertEqual(snap.broken_packages(DPKG)["items"], ["keepassxc"])

    def test_the_header_line_is_not_a_package(self):
        self.assertNotIn("The following packages have been unpacked but not yet configured.",
                         snap.broken_packages(DPKG)["items"])

    def test_an_empty_audit_is_ok_and_empty(self):
        answer = snap.broken_packages("")
        self.assertEqual(answer["state"], snap.OK)
        self.assertEqual(answer["items"], [])

    def test_a_source_that_was_not_read_is_unknown(self):
        self.assertEqual(snap.broken_packages(None)["state"], snap.UNKNOWN)


class BootTests(unittest.TestCase):
    def test_a_clean_boot_is_clean(self):
        self.assertEqual(snap.last_boot("boot finished done")["boot"], "clean")

    def test_a_failed_boot_is_failed(self):
        self.assertEqual(snap.last_boot("boot degraded")["boot"], "failed")

    def test_an_unclear_boot_says_unclear(self):
        self.assertEqual(snap.last_boot("something happened")["boot"], "unclear")

    def test_an_empty_answer_is_unknown(self):
        self.assertEqual(snap.last_boot("   ")["state"], snap.UNKNOWN)

    def test_a_source_that_was_not_read_is_unknown(self):
        self.assertEqual(snap.last_boot(None)["state"], snap.UNKNOWN)


class DiskTests(unittest.TestCase):
    def test_the_free_space_is_read(self):
        answer = snap.free_space(DF)
        self.assertEqual(answer["mounts"][0]["free_bytes"], 100000000000)

    def test_a_low_mount_is_flagged(self):
        self.assertIn("/", snap.free_space(DF, minimum_bytes=200 * 1024 ** 3)["low"])

    def test_a_healthy_mount_is_not_flagged(self):
        self.assertEqual(snap.free_space(DF, minimum_bytes=1024)["low"], [])

    def test_the_header_line_is_skipped(self):
        mounts = [item["mount"] for item in snap.free_space(DF)["mounts"]]
        self.assertNotIn("on", mounts)

    def test_output_with_no_mounts_is_unknown(self):
        self.assertEqual(snap.free_space("nothing here")["state"], snap.UNKNOWN)

    def test_a_minimum_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            snap.free_space(DF, minimum_bytes="big")

    def test_a_source_that_was_not_read_is_unknown(self):
        self.assertEqual(snap.free_space(None)["state"], snap.UNKNOWN)


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.picture = snap.snapshot({"services": SERVICES, "packages": DPKG,
                                      "boot": "boot finished done", "disks": DF})

    def test_the_four_sources_are_there(self):
        for name in ("services", "packages", "boot", "disks"):
            self.assertIn(name, self.picture)

    def test_a_complete_snapshot_has_no_unknown(self):
        self.assertTrue(self.picture["complete"])

    def test_a_missing_source_makes_it_incomplete(self):
        picture = snap.snapshot({"services": SERVICES})
        self.assertFalse(picture["complete"])

    def test_the_missing_sources_are_named(self):
        picture = snap.snapshot({"services": SERVICES})
        self.assertIn("packages", picture["unknown"])

    def test_the_line_counts_the_failed_services(self):
        self.assertIn("1", self.picture["line"])

    def test_the_line_mentions_what_could_not_be_read(self):
        picture = snap.snapshot({})
        self.assertIn("مش مقروء", picture["line"])

    def test_a_snapshot_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            snap.snapshot(["services"])

    def test_the_snapshot_decides_no_fault(self):
        self.assertNotIn("fault", self.picture)


class SourceTests(unittest.TestCase):
    def test_the_module_runs_nothing(self):
        source = (LIB / "health_snapshot.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "open(", "import socket", "systemctl "):
            self.assertNotIn(name, source)


if __name__ == "__main__":
    unittest.main()
