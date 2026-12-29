"""A restore is planned first, writes only with a yes, and deletes nothing."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import restore_plan
import snapshot_verify

HASH = "a" * 64
OTHER = "b" * 64


def entry(size=1, sha=HASH):
    return {"size": size, "sha256": sha}


def checkpoint(files=None):
    return snapshot_verify.record(
        "nightly", "2026-12-29T04:00:00Z", files if files is not None else {"a.txt": entry()}
    )


class Recorder(object):
    def __init__(self):
        self.calls = []

    def __call__(self, path):
        self.calls.append(path)


def planned(current=None):
    return restore_plan.plan(checkpoint(), current if current is not None else {"a.txt": entry()})


class PlanTests(unittest.TestCase):
    def test_a_matching_file_is_kept(self):
        report = planned()
        self.assertEqual([step["step"] for step in report["steps"]], ["keep"])

    def test_a_missing_file_would_be_written(self):
        report = planned({})
        self.assertEqual(report["steps"][0]["step"], "write")

    def test_a_different_hash_would_be_written(self):
        report = planned({"a.txt": entry(sha=OTHER)})
        self.assertEqual(report["steps"][0]["step"], "write")

    def test_a_different_size_would_be_written(self):
        report = planned({"a.txt": entry(size=9)})
        self.assertEqual(report["steps"][0]["step"], "write")

    def test_a_file_not_in_the_checkpoint_is_stashed(self):
        report = planned({"a.txt": entry(), "extra.txt": entry()})
        steps = [step["step"] for step in report["steps"]]
        self.assertIn("stash", steps)

    def test_a_plan_never_counts_a_delete(self):
        report = planned({"extra.txt": entry()})
        self.assertEqual(report["deletes"], 0)

    def test_the_plan_counts_its_own_steps(self):
        report = planned({"a.txt": entry(sha=OTHER), "extra.txt": entry()})
        self.assertEqual((report["writes"], report["keeps"], report["stashes"]), (1, 0, 1))

    def test_the_plan_names_the_checkpoint(self):
        self.assertEqual(planned()["checkpoint"], "nightly")

    def test_every_step_says_why(self):
        for step in planned({"a.txt": entry(sha=OTHER), "extra.txt": entry()})["steps"]:
            self.assertTrue(step["why"])

    def test_steps_are_in_a_stable_order(self):
        report = planned({"b.txt": entry(), "a.txt": entry()})
        self.assertEqual([step["path"] for step in report["steps"]], ["a.txt", "b.txt"])

    def test_a_tampered_checkpoint_is_refused(self):
        body = checkpoint({"a.txt": entry(), "b.txt": entry()})
        body["entries"]["b.txt"]["size"] = 99
        with self.assertRaises(ValueError):
            restore_plan.plan(body, {})

    def test_a_checkpoint_without_a_manifest_is_refused(self):
        body = checkpoint()
        del body["manifest"]
        with self.assertRaises(ValueError):
            restore_plan.plan(body, {})

    def test_an_empty_checkpoint_is_refused(self):
        body = {"name": "empty", "created": "2026-12-29T04:00:00Z", "entries": {}, "manifest": HASH}
        with self.assertRaises(ValueError):
            restore_plan.plan(body, {})

    def test_something_that_is_not_a_checkpoint_is_refused(self):
        with self.assertRaises(ValueError):
            restore_plan.plan(["a.txt"], {})


class RunTests(unittest.TestCase):
    def test_no_consent_means_nothing_happens(self):
        write, stash = Recorder(), Recorder()
        with self.assertRaises(PermissionError):
            restore_plan.run(planned({"a.txt": entry(sha=OTHER), "extra.txt": entry()}), False, write, stash)
        self.assertEqual(write.calls, [])
        self.assertEqual(stash.calls, [])

    def test_a_truthy_string_is_not_consent(self):
        with self.assertRaises(PermissionError):
            restore_plan.run(planned({}), "yes", Recorder(), Recorder())

    def test_consent_writes_the_files_that_need_it(self):
        write = Recorder()
        restore_plan.run(planned({}), True, write, Recorder())
        self.assertEqual(write.calls, ["a.txt"])

    def test_a_kept_file_is_not_written(self):
        write = Recorder()
        restore_plan.run(planned(), True, write, Recorder())
        self.assertEqual(write.calls, [])

    def test_a_stranger_is_stashed_not_deleted(self):
        stash = Recorder()
        restore_plan.run(planned({"a.txt": entry(), "extra.txt": entry()}), True, Recorder(), stash)
        self.assertEqual(stash.calls, ["extra.txt"])

    def test_a_run_reports_no_delete(self):
        report = restore_plan.run(planned({}), True, Recorder(), Recorder())
        self.assertEqual(report["deletes"], 0)

    def test_a_run_writes_one_line_for_the_log(self):
        report = restore_plan.run(planned({}), True, Recorder(), Recorder())
        self.assertIn("nightly", report["log"])
        self.assertIn("nothing deleted", report["log"])

    def test_a_writer_and_a_trash_mover_are_needed(self):
        with self.assertRaises(ValueError):
            restore_plan.run(planned(), True, None, Recorder())

    def test_a_plan_with_an_unknown_step_is_refused(self):
        bad = {"checkpoint": "nightly", "steps": [{"step": "delete", "path": "a.txt"}]}
        with self.assertRaises(ValueError):
            restore_plan.run(bad, True, Recorder(), Recorder())

    def test_run_needs_a_plan(self):
        with self.assertRaises(ValueError):
            restore_plan.run({"checkpoint": "nightly"}, True, Recorder(), Recorder())


if __name__ == "__main__":
    unittest.main()
