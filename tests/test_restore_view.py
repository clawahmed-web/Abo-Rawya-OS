"""A restore is planned from the archive, shown, and refused until it is agreed to."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import backup_view  # noqa: E402
import restore_plan  # noqa: E402
import restore_view  # noqa: E402


class Box(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="abo-rawya-restore-"))
        self.source = self.root / "config"
        self.source.mkdir()
        (self.source / "preferences.json").write_text('{"theme": "aurora"}', encoding="utf-8")
        (self.source / "notes.txt").write_text("hello", encoding="utf-8")
        self.target = self.root / "backups"
        self.made = backup_view.create(self.source, self.target, name="a.tar.gz")
        # What the machine looks like after the backup: one file gone, one changed.
        self.live = self.root / "live"
        self.live.mkdir()
        (self.live / "preferences.json").write_text('{"theme": "neon"}', encoding="utf-8")
        (self.live / "stranger.txt").write_text("not in the backup", encoding="utf-8")


class Contents(Box):
    def test_the_archive_is_read_file_by_file(self):
        found = backup_view.contents(self.made["path"])
        self.assertEqual(sorted(found), ["notes.txt", "preferences.json"])
        self.assertGreater(found["notes.txt"]["size"], 0)
        self.assertEqual(len(found["notes.txt"]["sha256"]), 64)

    def test_the_checkpoint_made_from_it_verifies(self):
        record = restore_view.checkpoint(self.made["path"])
        found = backup_view.contents(self.made["path"])
        self.assertEqual(record["entries"], found)
        self.assertEqual(record["manifest"], restore_plan.snapshot_verify.manifest_digest(record))

    def test_an_archive_with_nothing_in_it_is_refused(self):
        import tarfile
        empty = self.root / "empty.tar.gz"
        with tarfile.open(empty, "w:gz"):
            pass
        with self.assertRaises(ValueError):
            restore_view.checkpoint(empty)


class Plan(Box):
    def test_the_plan_names_every_file_and_what_would_happen_to_it(self):
        planned = restore_view.plan_for(self.made["path"], self.live)
        steps = {step["path"]: step["step"] for step in planned["steps"]}
        self.assertEqual(steps["notes.txt"], "write")          # missing now
        self.assertEqual(steps["preferences.json"], "write")   # changed now
        self.assertEqual(steps["stranger.txt"], "stash")       # not in the backup
        self.assertEqual(planned["deletes"], 0)

    def test_a_machine_that_already_matches_needs_no_writes(self):
        planned = restore_view.plan_for(self.made["path"], self.source)
        self.assertEqual(planned["writes"], 0)
        self.assertEqual(planned["stashes"], 0)

    def test_the_summary_is_a_sentence_about_the_plan(self):
        planned = restore_view.plan_for(self.made["path"], self.live)
        line = restore_view.summary_line(planned, "en")
        # The count is said in words the language counts with, not "2 would be
        # written": a Latin digit in front of an Arabic verb reads wrong, and the
        # owner reads the Arabic with his own eyes.
        self.assertIn("Two files would be written", line)   # a sentence starts with a capital
        self.assertIn("one file would be moved aside", line)
        self.assertTrue(line.endswith("."))
        self.assertEqual(restore_view.summary_line(
            restore_view.plan_for(self.made["path"], self.source), "en"),
            "Everything already matches this backup. Nothing would be written.")


class Consent(Box):
    def test_the_restore_refuses_to_run_without_a_yes(self):
        planned = restore_view.plan_for(self.made["path"], self.live)
        written = []
        with self.assertRaises(PermissionError):
            restore_view.run(planned, False, written.append, written.append)
        with self.assertRaises(PermissionError):
            restore_view.run(planned, None, written.append, written.append)
        self.assertEqual(written, [])

    def test_with_a_yes_it_writes_and_stashes_and_deletes_nothing(self):
        planned = restore_view.plan_for(self.made["path"], self.live)
        written, stashed = [], []
        result = restore_view.run(planned, True, written.append, stashed.append)
        self.assertEqual(sorted(written), ["notes.txt", "preferences.json"])
        self.assertEqual(stashed, ["stranger.txt"])
        self.assertEqual(result["deletes"], 0)
        self.assertIn("nothing deleted", result["log"])
        self.assertIn("2 written", result["line"])

    def test_the_screen_offers_a_button_only_when_there_is_a_plan(self):
        empty = restore_view.screen(None, self.live, "en")
        self.assertFalse(empty["can_run"])
        self.assertEqual(empty["rows"], [])
        self.assertEqual(empty["empty"], "There is no backup to restore from yet.")
        ready = restore_view.screen(self.made["path"], self.live, "en")
        self.assertTrue(ready["can_run"])
        self.assertTrue(ready["consent"].strip())
        self.assertEqual(len(ready["rows"]), 3)

    def test_the_screen_speaks_arabic(self):
        screen = restore_view.screen(self.made["path"], self.live, "ar")
        self.assertEqual(screen["title"], "استرجاع من نسخة")
        actions = set(row["action"] for row in screen["rows"])
        self.assertIn("يتكتب", actions)
        self.assertIn("يتنقل جانبًا", actions)
        self.assertIn("هيتنقل جانبًا", screen["summary"])

    def test_a_long_plan_says_how_much_it_left_out(self):
        screen = restore_view.screen(self.made["path"], self.live, "en", limit=2)
        self.assertEqual(len(screen["rows"]), 2)
        self.assertIn("first 2 of 3", screen["rows_note"])


if __name__ == "__main__":
    unittest.main()


class Which(Box):
    def test_the_section_says_which_backup_it_would_go_back_to(self):
        """Two backups on the machine and the screen has to name the one it means."""
        screen = restore_view.screen(self.made["path"], self.live, "ar")
        name = self.made["path"].rsplit("/", 1)[-1]
        self.assertIn(name, screen["source"])
        self.assertIn("النسخة:", screen["source"])

    def test_a_file_that_would_be_moved_says_where_it_goes(self):
        """The page never says "nothing is deleted" without saying where things go."""
        screen = restore_view.screen(self.made["path"], self.live, "ar")
        self.assertTrue(screen["stash_note"])
        self.assertIn("restore-stash/", screen["stash_note"])
        # The line above the note already says nothing is deleted; the note says
        # where a moved file lands and does not repeat it.
        self.assertNotIn("بتتحذف", screen["stash_note"])

    def test_a_plan_with_nothing_to_move_says_nothing_about_moving(self):
        screen = restore_view.screen(self.made["path"], self.source, "en")
        self.assertEqual(screen["stash_note"], "")
