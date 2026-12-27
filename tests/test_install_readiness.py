import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from install_readiness import build_readiness, describe
from installer_profile_document import build_document

OK_STORAGE = {"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]}
NO_SNAPSHOT_STORAGE = {"state": "ok", "reason": "", "snapshots": []}
UNAVAILABLE_STORAGE = {"state": "unavailable", "reason": "the snapshot root does not exist", "snapshots": []}
BOUND_DRIVERS = {"device_count": 4, "unbound_count": 0, "unbound": []}
UNBOUND_DRIVERS = {"device_count": 4, "unbound_count": 1, "unbound": [{"slot": "00:1f.3"}]}


class BuildReadinessTests(unittest.TestCase):
    def document(self, selection=("office",)):
        return build_document("Ahmed laptop", list(selection))

    def test_ready_when_nothing_is_outstanding(self):
        report = build_readiness(
            profile_document=self.document(()),
            storage_summary=OK_STORAGE,
            driver_summary=BOUND_DRIVERS,
        )
        self.assertEqual(report["state"], "ready")
        self.assertEqual(report["blockers"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["profile_name"], "Ahmed laptop")

    def test_unavailable_storage_blocks(self):
        report = build_readiness(
            profile_document=self.document(()),
            storage_summary=UNAVAILABLE_STORAGE,
            driver_summary=BOUND_DRIVERS,
        )
        self.assertEqual(report["state"], "blocked")
        self.assertIn("Storage facts are unavailable", report["blockers"][0])

    def test_unbound_devices_and_external_requirements_need_attention(self):
        report = build_readiness(
            profile_document=self.document(("office",)),
            storage_summary=OK_STORAGE,
            driver_summary=UNBOUND_DRIVERS,
        )
        self.assertEqual(report["state"], "attention")
        self.assertEqual(report["drivers"]["unbound_count"], 1)
        self.assertTrue(any("no kernel driver" in warning for warning in report["warnings"]))
        self.assertTrue(any("external requirement" in warning for warning in report["warnings"]))

    def test_no_recovery_snapshot_is_a_warning_not_a_blocker(self):
        report = build_readiness(
            profile_document=self.document(()),
            storage_summary=NO_SNAPSHOT_STORAGE,
            driver_summary=BOUND_DRIVERS,
        )
        self.assertEqual(report["state"], "attention")
        self.assertTrue(any("recovery snapshot" in warning for warning in report["warnings"]))

    def test_package_count_follows_the_plan(self):
        report = build_readiness(
            profile_document=self.document(("office", "development")),
            storage_summary=OK_STORAGE,
            driver_summary=BOUND_DRIVERS,
        )
        self.assertGreater(report["package_count"], 5)
        self.assertEqual(report["selection"], ["office", "development"])

    def test_rejects_bad_inputs(self):
        document = self.document(())
        with self.assertRaises(ValueError):
            build_readiness(profile_document={"schema_version": 9}, storage_summary=OK_STORAGE, driver_summary=BOUND_DRIVERS)
        with self.assertRaises(ValueError):
            build_readiness(profile_document=document, storage_summary={"state": "maybe"}, driver_summary=BOUND_DRIVERS)
        with self.assertRaises(ValueError):
            build_readiness(profile_document=document, storage_summary=OK_STORAGE,
                            driver_summary={"device_count": 2, "unbound_count": 3})
        with self.assertRaises(ValueError):
            build_readiness(profile_document=document, storage_summary=OK_STORAGE,
                            driver_summary={"device_count": -1, "unbound_count": 0})
        with self.assertRaises(ValueError):
            build_readiness(profile_document=document, storage_summary=OK_STORAGE, driver_summary="nope")


class DescribeTests(unittest.TestCase):
    def test_describes_each_state(self):
        ready = {"state": "ready", "profile_name": "Work", "package_count": 12}
        self.assertIn("is ready", describe(ready))
        attention = {"state": "attention", "profile_name": "Work", "warnings": ["a", "b"]}
        self.assertIn("2 point(s) to review", describe(attention))
        blocked = {"state": "blocked", "profile_name": "Work", "blockers": ["Storage facts are unavailable"]}
        self.assertIn("cannot start", describe(blocked))
        with self.assertRaises(ValueError):
            describe({"state": "unknown"})
        with self.assertRaises(ValueError):
            describe("nope")


if __name__ == "__main__":
    unittest.main()
