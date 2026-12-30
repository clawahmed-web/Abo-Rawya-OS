"""An update that can be taken back: snapshot first, digests checked, rollback ready."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import update_transaction as update


SHOT = {"verified": True, "digest": "b" * 64, "version": "1.3"}
FILES = [{"path": "usr/bin/x", "sha256": "a" * 64}]


def plan(**kwargs):
    base = {"current": "1.3", "target": "1.4", "manifest": FILES, "snapshot": dict(SHOT),
            "free_mb": 5000, "needed_mb": 1000}
    base.update(kwargs)
    return update.plan(base["current"], base["target"], base["manifest"],
                       base["snapshot"], base["free_mb"], base["needed_mb"],
                       running=base.get("running", False))


class VersionTests(unittest.TestCase):
    def test_a_plain_version_is_numbers(self):
        self.assertEqual(update.version("1.3"), (1, 3))

    def test_a_longer_version_is_read_whole(self):
        self.assertEqual(update.version("1.10.2"), (1, 10, 2))

    def test_ten_is_newer_than_nine(self):
        self.assertTrue(update.newer("1.10", "1.9"))

    def test_the_same_version_is_not_newer(self):
        self.assertFalse(update.newer("1.3", "1.3"))

    def test_an_older_version_is_not_newer(self):
        self.assertFalse(update.newer("1.2", "1.3"))

    def test_a_version_that_is_not_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            update.version("v1.3")

    def test_an_empty_version_is_refused(self):
        with self.assertRaises(ValueError):
            update.version("  ")


class PlanTests(unittest.TestCase):
    def test_a_good_update_is_ready(self):
        self.assertEqual(plan()["state"], update.READY)

    def test_a_ready_plan_says_which_version_comes(self):
        self.assertEqual(plan()["version"], "1.4")

    def test_a_ready_plan_counts_the_files(self):
        self.assertEqual(plan()["files"], 1)

    def test_a_ready_plan_carries_the_snapshot_digest(self):
        self.assertEqual(plan()["snapshot"], "b" * 64)

    def test_the_steps_start_with_the_snapshot(self):
        self.assertIn("لقطة", plan()["steps"][0])

    def test_the_steps_verify_before_swapping(self):
        steps = plan()["steps"]
        self.assertLess(steps.index([s for s in steps if "بصمة" in s][0]),
                        steps.index([s for s in steps if "بدّل" in s][0]))

    def test_the_steps_end_with_the_way_back(self):
        self.assertIn("ارجع للقطة", plan()["steps"][-1])

    def test_an_older_target_is_refused(self):
        self.assertEqual(plan(target="1.2")["state"], update.REFUSED)

    def test_the_same_version_is_refused(self):
        self.assertEqual(plan(target="1.3")["state"], update.REFUSED)

    def test_a_refusal_carries_its_reason(self):
        self.assertEqual(plan(target="1.2")["reason"], update.NOT_NEWER)

    def test_a_refusal_has_no_steps(self):
        self.assertEqual(plan(target="1.2")["steps"], [])


class SnapshotTests(unittest.TestCase):
    def test_no_snapshot_is_refused(self):
        self.assertEqual(plan(snapshot=None)["state"], update.REFUSED)

    def test_a_snapshot_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            plan(snapshot="snapshot")

    def test_an_unverified_snapshot_is_refused(self):
        self.assertEqual(plan(snapshot={"verified": False, "digest": "b" * 64})["reason"],
                         update.NO_SNAPSHOT)

    def test_a_snapshot_without_a_digest_is_refused(self):
        self.assertEqual(plan(snapshot={"verified": True})["reason"], update.NO_SNAPSHOT)

    def test_a_snapshot_with_a_short_digest_is_refused(self):
        self.assertEqual(plan(snapshot={"verified": True, "digest": "abc"})["reason"],
                         update.NO_SNAPSHOT)

    def test_a_snapshot_from_another_version_is_refused(self):
        self.assertEqual(plan(snapshot={"verified": True, "digest": "b" * 64,
                                        "version": "1.2"})["reason"], update.SNAPSHOT_OTHER)

    def test_a_snapshot_without_a_version_is_accepted(self):
        self.assertEqual(plan(snapshot={"verified": True, "digest": "b" * 64})["state"],
                         update.READY)


class ManifestTests(unittest.TestCase):
    def test_an_empty_manifest_is_refused(self):
        with self.assertRaises(ValueError):
            plan(manifest=[])

    def test_a_manifest_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            plan(manifest="files")

    def test_a_file_without_a_path_is_refused(self):
        with self.assertRaises(ValueError):
            plan(manifest=[{"sha256": "a" * 64}])

    def test_a_file_without_a_digest_is_refused(self):
        with self.assertRaises(ValueError):
            plan(manifest=[{"path": "x"}])

    def test_a_digest_that_is_not_sha256_is_refused(self):
        with self.assertRaises(ValueError):
            plan(manifest=[{"path": "x", "sha256": "abc"}])

    def test_a_digest_in_capitals_is_accepted(self):
        self.assertEqual(plan(manifest=[{"path": "x", "sha256": "A" * 64}])["state"],
                         update.READY)

    def test_a_file_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            plan(manifest=["x"])


class SpaceTests(unittest.TestCase):
    def test_too_little_space_is_refused(self):
        self.assertEqual(plan(free_mb=1000, needed_mb=1000)["reason"], update.NO_SPACE)

    def test_the_reserve_has_to_stay_free(self):
        self.assertEqual(plan(free_mb=1400, needed_mb=1000)["reason"], update.NO_SPACE)

    def test_exactly_enough_with_the_reserve_is_ready(self):
        self.assertEqual(plan(free_mb=1512, needed_mb=1000)["state"], update.READY)

    def test_a_negative_space_is_refused(self):
        with self.assertRaises(ValueError):
            plan(free_mb=-1)

    def test_a_space_that_is_not_a_whole_number_is_refused(self):
        with self.assertRaises(ValueError):
            plan(free_mb=10.5)

    def test_a_true_space_is_refused(self):
        with self.assertRaises(ValueError):
            plan(free_mb=True)


class RunningTests(unittest.TestCase):
    def test_a_second_update_is_refused(self):
        self.assertEqual(plan(running=True)["reason"], update.ALREADY_RUNNING)

    def test_a_second_update_has_no_steps(self):
        self.assertEqual(plan(running=True)["steps"], [])

    def test_a_running_flag_that_is_not_true_or_false_is_refused(self):
        with self.assertRaises(ValueError):
            plan(running="yes")


class RollbackTests(unittest.TestCase):
    def record(self, **kwargs):
        base = {"from": "1.3", "to": "1.4", "snapshot": dict(SHOT)}
        base.update(kwargs)
        return update.rollback(base)

    def test_a_rollback_is_ready(self):
        self.assertEqual(self.record()["state"], update.READY)

    def test_a_rollback_returns_to_the_old_version(self):
        self.assertEqual(self.record()["to"], "1.3")

    def test_the_rollback_steps_restore_the_snapshot(self):
        self.assertIn("اللقطة", self.record()["steps"][1])

    def test_the_rollback_ends_by_checking_the_old_version(self):
        self.assertIn("1.3", self.record()["steps"][-1])

    def test_a_rollback_without_a_snapshot_is_refused(self):
        self.assertEqual(self.record(snapshot={})["reason"], update.NO_SNAPSHOT)

    def test_a_rollback_from_another_version_is_refused(self):
        self.assertEqual(self.record(snapshot={"verified": True, "digest": "b" * 64,
                                               "version": "1.2"})["reason"], update.SNAPSHOT_OTHER)

    def test_a_record_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            update.rollback("1.3")

    def test_a_record_without_versions_is_refused(self):
        with self.assertRaises(ValueError):
            update.rollback({"snapshot": dict(SHOT)})


class DescribeTests(unittest.TestCase):
    def test_a_ready_answer_reads_as_ready(self):
        self.assertIn("جاهز", update.describe(plan()))

    def test_a_refused_answer_starts_with_refused(self):
        self.assertTrue(update.describe(plan(target="1.2")).startswith("مرفوض"))

    def test_an_unknown_answer_is_refused(self):
        with self.assertRaises(ValueError):
            update.describe({"state": "maybe"})

    def test_the_module_writes_nothing(self):
        source = (LIB / "update_transaction.py").read_text(encoding="utf-8")
        for word in ("open(", "shutil", "subprocess", "os.remove"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
