"""An update that never finished is found at the next start, and nothing is guessed."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

import interrupted_update  # noqa: E402
import snapshot_verify  # noqa: E402

FILES = {"etc/hosts": {"size": 3, "sha256": "b" * 64}}
RECORD = snapshot_verify.record("before the update", "2026-12-29T04:00:00Z", FILES)
SNAPSHOT = {"verified": True, "digest": RECORD["manifest"], "version": "1.4",
            "entries": RECORD["entries"], "manifest": RECORD["manifest"]}


class TheMarkerSurvivesThePowerCut(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.home = self.folder.name

    def tearDown(self):
        self.folder.cleanup()

    def test_no_marker_is_the_ordinary_start(self):
        self.assertIsNone(interrupted_update.read(self.home))
        answer = interrupted_update.verdict(None, "1.4")
        self.assertEqual(answer["state"], interrupted_update.QUIET)
        self.assertEqual(answer["action"], "none")

    def test_the_marker_is_written_whole_and_read_back(self):
        interrupted_update.begin("1.4", "1.5", SNAPSHOT, config_home=self.home, now=100)
        marker = interrupted_update.read(self.home)
        self.assertEqual(marker["from"], "1.4")
        self.assertEqual(marker["to"], "1.5")
        self.assertEqual(marker["started_at"], 100)
        self.assertFalse(os.path.exists(os.path.join(
            self.home, "abo-rawya", "update-in-progress.json.new")))

    def test_a_marker_that_cannot_be_read_is_an_answer_not_a_quiet_start(self):
        path = interrupted_update.marker_path(self.home)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json", encoding="utf-8")
        answer = interrupted_update.verdict(interrupted_update.read(self.home), "1.4")
        self.assertEqual(answer["state"], interrupted_update.UNKNOWN)
        self.assertEqual(answer["action"], "ask")

    def test_a_finished_update_only_leaves_a_stale_marker(self):
        interrupted_update.begin("1.4", "1.5", SNAPSHOT, config_home=self.home)
        answer = interrupted_update.verdict(interrupted_update.read(self.home), "1.5")
        self.assertEqual(answer["state"], interrupted_update.FINISHED)
        self.assertEqual(answer["action"], "clear")
        self.assertIsNone(answer["rollback"])
        self.assertTrue(interrupted_update.clear(self.home))
        self.assertIsNone(interrupted_update.read(self.home))

    def test_an_update_that_did_not_finish_gets_the_rollback_plan(self):
        interrupted_update.begin("1.4", "1.5", SNAPSHOT, config_home=self.home)
        answer = interrupted_update.verdict(interrupted_update.read(self.home), "1.4")
        self.assertEqual(answer["state"], interrupted_update.INTERRUPTED)
        self.assertEqual(answer["action"], "rollback")
        self.assertTrue(answer["rollback"]["allowed"])
        self.assertEqual(answer["rollback"]["to"], "1.4")

    def test_a_snapshot_that_does_not_match_stops_the_promise(self):
        interrupted_update.begin("1.4", "1.5", SNAPSHOT, config_home=self.home)
        answer = interrupted_update.verdict(interrupted_update.read(self.home), "1.4",
                                            actual_snapshot={"etc/hosts": {"size": 1, "sha256": "b" * 64}})
        self.assertEqual(answer["state"], interrupted_update.INTERRUPTED)
        self.assertEqual(answer["action"], "ask")
        self.assertFalse(answer["snapshot_ok"])

    def test_a_version_that_is_neither_is_unknown_rather_than_guessed(self):
        interrupted_update.begin("1.4", "1.5", SNAPSHOT, config_home=self.home)
        answer = interrupted_update.verdict(interrupted_update.read(self.home), "1.6")
        self.assertEqual(answer["state"], interrupted_update.UNKNOWN)
        self.assertEqual(answer["action"], "ask")
        self.assertIsNone(answer["rollback"])

    def test_a_marker_without_its_two_versions_asks_instead_of_raising(self):
        # A start that raises is a start that does not come up. An unreadable marker is
        # an answer: unknown, and the owner decides.
        answer = interrupted_update.verdict({"format": 1}, "1.4")
        self.assertEqual(answer["state"], interrupted_update.UNKNOWN)
        self.assertEqual(answer["action"], "ask")

    def test_the_marker_lands_in_the_program_config_folder(self):
        path = interrupted_update.marker_path(self.home)
        self.assertEqual(path.parent.name, "abo-rawya")
        self.assertEqual(path.name, "update-in-progress.json")

    def test_a_version_that_is_not_numbers_is_refused(self):
        with self.assertRaises(ValueError):
            interrupted_update.begin("1.4", "beta", SNAPSHOT, config_home=self.home)


if __name__ == "__main__":
    unittest.main()
