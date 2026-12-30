"""What going back to a checkpoint actually means, before anything moves."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import rollback_plan as back


def entry(path, before="aaa", after="bbb"):
    return {"path": path,
            "before": None if before is None else {"sha256": before},
            "after": None if after is None else {"sha256": after}}


def checkpoint(*entries):
    return {"id": "cp1", "entries": list(entries)}


class RestoreTests(unittest.TestCase):
    def test_an_edited_file_is_put_back(self):
        answer = back.plan(checkpoint(entry("a.txt")))
        self.assertEqual(answer["steps"][0]["action"], back.RESTORE)

    def test_the_plan_carries_the_old_digest(self):
        answer = back.plan(checkpoint(entry("a.txt")))
        self.assertEqual(answer["steps"][0]["sha256"], "aaa")

    def test_a_file_the_change_created_is_removed(self):
        answer = back.plan(checkpoint(entry("new.txt", before=None, after="bbb")))
        self.assertEqual(answer["steps"][0]["action"], back.REMOVE)

    def test_a_file_with_no_verified_digest_is_left_alone(self):
        answer = back.plan(checkpoint(entry("a.txt", before=None, after=None)))
        self.assertEqual(answer["steps"][0]["action"], back.KEEP)

    def test_the_restore_list_names_the_paths(self):
        answer = back.plan(checkpoint(entry("a.txt"), entry("b.txt")))
        self.assertEqual(answer["restore"], ["b.txt", "a.txt"])

    def test_the_remove_list_names_the_new_files(self):
        answer = back.plan(checkpoint(entry("new.txt", before=None, after="bbb")))
        self.assertEqual(answer["remove"], ["new.txt"])


class OrderTests(unittest.TestCase):
    def test_the_plan_walks_the_reverse_of_application(self):
        answer = back.plan(checkpoint(entry("a.txt"), entry("b.txt"), entry("c.txt")))
        self.assertEqual([step["path"] for step in answer["steps"]],
                         ["c.txt", "b.txt", "a.txt"])

    def test_the_first_applied_is_last_in_the_plan(self):
        answer = back.plan(checkpoint(entry("first.txt"), entry("second.txt")))
        self.assertEqual(answer["steps"][-1]["path"], "first.txt")


class ConflictTests(unittest.TestCase):
    def test_a_file_changed_after_the_checkpoint_needs_a_word(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": "ccc"})
        self.assertEqual(answer["state"], back.NEEDS_WORD)

    def test_the_conflicting_file_is_not_put_back(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": "ccc"})
        self.assertEqual(answer["steps"][0]["action"], back.KEEP)

    def test_the_conflict_is_named(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": "ccc"})
        self.assertEqual(answer["conflicts"], ["a.txt"])

    def test_a_file_that_still_matches_is_restored(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": "bbb"})
        self.assertEqual(answer["state"], back.READY)

    def test_a_file_that_is_gone_is_restored(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": None})
        self.assertEqual(answer["steps"][0]["action"], back.RESTORE)

    def test_one_conflict_stops_the_whole_plan_from_being_safe(self):
        answer = back.plan(checkpoint(entry("a.txt"), entry("b.txt")), {"b.txt": "ccc"})
        self.assertFalse(answer["safe"])


class UnknownTests(unittest.TestCase):
    def test_a_checkpoint_with_no_digests_is_unknown(self):
        answer = back.plan(checkpoint(entry("a.txt", before=None, after=None)))
        self.assertEqual(answer["state"], back.UNKNOWN)

    def test_nothing_moves_when_it_is_unknown(self):
        answer = back.plan(checkpoint(entry("a.txt", before=None, after=None)))
        self.assertEqual(answer["steps"][0]["action"], back.KEEP)

    def test_a_mixed_checkpoint_needs_a_word(self):
        answer = back.plan(checkpoint(entry("a.txt"), entry("b.txt", before=None, after=None)))
        self.assertEqual(answer["state"], back.NEEDS_WORD)

    def test_the_unknown_path_is_named(self):
        answer = back.plan(checkpoint(entry("a.txt", before=None, after=None)))
        self.assertEqual(answer["unknown"], ["a.txt"])

    def test_a_plan_with_work_and_no_unknown_is_safe(self):
        self.assertTrue(back.plan(checkpoint(entry("a.txt")))["safe"])


class RefusalTests(unittest.TestCase):
    def test_a_checkpoint_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan(["a.txt"])

    def test_a_checkpoint_without_entries_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan({"id": "cp1"})

    def test_an_empty_checkpoint_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan(checkpoint())

    def test_an_entry_without_a_path_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan(checkpoint({"before": {"sha256": "aaa"}}))

    def test_an_entry_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan(checkpoint("a.txt"))

    def test_a_state_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan(checkpoint(entry("a.txt")), "bbb")

    def test_a_state_with_a_bad_digest_is_refused(self):
        with self.assertRaises(ValueError):
            back.plan(checkpoint(entry("a.txt")), {"a.txt": 5})


class LineTests(unittest.TestCase):
    def test_the_line_for_ready(self):
        self.assertIn("جاهز", back.plan(checkpoint(entry("a.txt")))["line"])

    def test_the_line_for_unknown(self):
        answer = back.plan(checkpoint(entry("a.txt", before=None, after=None)))
        self.assertIn("مش معروف", answer["line"])

    def test_the_line_for_a_conflict(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": "ccc"})
        self.assertIn("كلمة المالك", answer["line"])

    def test_the_line_counts_the_conflicts(self):
        answer = back.plan(checkpoint(entry("a.txt")), {"a.txt": "ccc"})
        self.assertIn("1", answer["line"])

    def test_a_bad_state_is_refused(self):
        with self.assertRaises(ValueError):
            back.describe("done", [], [], [])


class SourceTests(unittest.TestCase):
    def test_the_module_touches_no_disk(self):
        source = (LIB / "rollback_plan.py").read_text(encoding="utf-8")
        for name in ("import os", "shutil", "open(", "subprocess", "socket"):
            self.assertNotIn(name, source)

    def test_the_module_has_no_delete_call(self):
        source = (LIB / "rollback_plan.py").read_text(encoding="utf-8")
        for name in ("os.remove", "unlink", "rmtree"):
            self.assertNotIn(name, source)


if __name__ == "__main__":
    unittest.main()
