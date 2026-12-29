"""A sync plan copies and never deletes, and a conflict keeps both copies."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import sync_plan


def entry(size=10, mtime=1):
    return {"size": size, "mtime": mtime}


class Recorder(object):
    def __init__(self):
        self.calls = []

    def __call__(self, action, path):
        self.calls.append((action, path))


class DirectionTests(unittest.TestCase):
    def setUp(self):
        self.local = {"a.txt": entry(), "b.txt": entry()}
        self.remote = {"c.txt": entry()}

    def test_up_only_uploads(self):
        planned = sync_plan.plan(self.local, self.remote, "up")
        self.assertEqual([item["action"] for item in planned["actions"]], ["upload", "upload"])

    def test_down_only_downloads(self):
        planned = sync_plan.plan(self.local, self.remote, "down")
        self.assertEqual([item["action"] for item in planned["actions"]], ["download"])

    def test_both_does_both(self):
        planned = sync_plan.plan(self.local, self.remote, "both")
        self.assertEqual(len(planned["actions"]), 3)

    def test_an_unknown_direction_is_refused(self):
        with self.assertRaises(ValueError):
            sync_plan.plan(self.local, self.remote, "sideways")

    def test_a_file_that_is_the_same_on_both_sides_is_left_alone(self):
        planned = sync_plan.plan({"a.txt": entry()}, {"a.txt": entry()}, "both")
        self.assertEqual(planned["actions"], [])


class ConflictTests(unittest.TestCase):
    def test_a_different_size_is_a_conflict(self):
        planned = sync_plan.plan({"a.txt": entry(size=1)}, {"a.txt": entry(size=2)}, "both")
        self.assertEqual(len(planned["conflicts"]), 1)

    def test_a_different_time_is_a_conflict(self):
        planned = sync_plan.plan({"a.txt": entry(mtime=1)}, {"a.txt": entry(mtime=2)}, "both")
        self.assertEqual(len(planned["conflicts"]), 1)

    def test_a_conflict_keeps_both_copies(self):
        planned = sync_plan.plan({"a.txt": entry(size=1)}, {"a.txt": entry(size=2)}, "both")
        self.assertEqual(planned["conflicts"][0]["keep"], ["a.txt.local", "a.txt.remote"])

    def test_a_conflict_is_never_an_overwrite(self):
        planned = sync_plan.plan({"a.txt": entry(size=1)}, {"a.txt": entry(size=2)}, "both")
        actions = [item["action"] for item in planned["actions"]]
        self.assertNotIn("overwrite", actions)


class DeleteTests(unittest.TestCase):
    def test_a_plan_has_no_deletes(self):
        planned = sync_plan.plan({"a.txt": entry()}, {"b.txt": entry()}, "both")
        self.assertEqual(planned["deletes"], [])

    def test_a_file_only_on_the_far_side_is_never_removed_here(self):
        planned = sync_plan.plan({"a.txt": entry()}, {"b.txt": entry()}, "up")
        self.assertEqual([item["path"] for item in planned["actions"]], ["a.txt"])

    def test_a_file_only_here_is_never_removed_there(self):
        planned = sync_plan.plan({"a.txt": entry()}, {"b.txt": entry()}, "down")
        self.assertEqual([item["path"] for item in planned["actions"]], ["b.txt"])

    def test_the_report_says_zero_deletes(self):
        planned = sync_plan.plan({"a.txt": entry()}, {}, "up")
        self.assertEqual(sync_plan.report(planned)["deletes"], 0)


class ConsentTests(unittest.TestCase):
    def setUp(self):
        self.recorder = Recorder()

    def test_nothing_moves_without_a_yes(self):
        answer = sync_plan.run({"a.txt": entry()}, {}, self.recorder)
        self.assertFalse(answer["ran"])
        self.assertEqual(self.recorder.calls, [])

    def test_the_refusal_says_nothing_moved(self):
        answer = sync_plan.run({"a.txt": entry()}, {}, self.recorder)
        self.assertIn("مفيش حاجة بتتنقل", answer["message"])

    def test_with_a_yes_the_transfer_is_called(self):
        answer = sync_plan.run({"a.txt": entry()}, {}, self.recorder, consent=True)
        self.assertTrue(answer["ran"])
        self.assertEqual(self.recorder.calls, [("upload", "a.txt")])

    def test_what_was_done_is_listed(self):
        answer = sync_plan.run({"a.txt": entry()}, {}, self.recorder, consent=True)
        self.assertEqual(answer["done"][0]["path"], "a.txt")

    def test_conflicts_are_handed_back_not_carried_out(self):
        answer = sync_plan.run({"a.txt": entry(size=1)}, {"a.txt": entry(size=2)},
                               self.recorder, direction="both", consent=True)
        self.assertEqual(len(answer["conflicts"]), 1)
        self.assertEqual(self.recorder.calls, [])

    def test_a_transfer_that_is_not_a_function_is_refused(self):
        with self.assertRaises(ValueError):
            sync_plan.run({}, {}, "curl")


class IndexTests(unittest.TestCase):
    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            sync_plan.plan({"a.txt": {"size": -1}}, {})

    def test_an_entry_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            sync_plan.plan({"a.txt": 10}, {})

    def test_an_empty_index_is_fine(self):
        self.assertEqual(sync_plan.plan({}, {}, "up")["actions"], [])


class ReportTests(unittest.TestCase):
    def test_the_report_counts_the_bytes_each_way(self):
        planned = sync_plan.plan({"a.txt": entry(size=5)}, {"b.txt": entry(size=7)}, "both")
        report = sync_plan.report(planned)
        self.assertEqual(report["upload_bytes"], 5)
        self.assertEqual(report["download_bytes"], 7)

    def test_the_report_names_the_conflict_policy(self):
        self.assertEqual(sync_plan.report(sync_plan.plan({}, {}))["policy"], "keep_both")


if __name__ == "__main__":
    unittest.main()
