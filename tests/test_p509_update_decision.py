"""The owner's answer is written down, and the next login acts on it instead of asking again."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya")
sys.path.insert(0, LIB)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import first_boot  # noqa: E402
import first_boot_gate  # noqa: E402
import first_boot_launch  # noqa: E402
import interrupted_update  # noqa: E402
import snapshot_verify  # noqa: E402
import update_at_start  # noqa: E402
import update_decision  # noqa: E402

FILES = {"etc/hosts": {"size": 3, "sha256": "b" * 64}}
RECORD = snapshot_verify.record("before the update", "2026-12-29T04:00:00Z", FILES)
SNAPSHOT = dict(RECORD, verified=True, digest=RECORD["manifest"], version="1.0")

try:
    from PyQt6.QtWidgets import QApplication
    HAVE_QT = True
except ModuleNotFoundError:
    HAVE_QT = False


class TheAnswerIsWrittenDown(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.config = self.folder.name
        self.marker = interrupted_update.begin("1.0", "1.1", SNAPSHOT,
                                               config_home=self.config)

    def test_a_decision_is_tied_to_the_update_it_answers(self):
        written = update_decision.record(update_decision.CONTINUE, self.marker,
                                         config_home=self.config, now=100)
        self.assertEqual(written["choice"], update_decision.CONTINUE)
        self.assertEqual(written["from"], "1.0")
        self.assertEqual(written["to"], "1.1")
        self.assertEqual(update_decision.read(self.config), written)
        self.assertTrue(update_decision.matches(written, self.marker))

    def test_a_decision_for_another_update_does_not_match(self):
        written = update_decision.record(update_decision.CONTINUE, self.marker,
                                         config_home=self.config)
        other = dict(self.marker, started_at=self.marker["started_at"] + 5)
        self.assertFalse(update_decision.matches(written, other))
        self.assertFalse(update_decision.matches(written, {}))

    def test_only_the_choice_that_can_be_carried_out_is_recorded(self):
        with self.assertRaises(ValueError):
            update_decision.record("rollback", self.marker, config_home=self.config)
        self.assertIsNone(update_decision.read(self.config))

    def test_an_unreadable_decision_is_not_an_answer(self):
        path = update_decision.path(self.config)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{ not json", encoding="utf-8")
        self.assertTrue(update_decision.read(self.config)["unreadable"])
        self.assertFalse(update_decision.matches(update_decision.read(self.config), self.marker))

    def test_the_decision_goes_where_the_login_reads_it(self):
        self.assertEqual(update_decision.path(self.config),
                         interrupted_update.marker_path(self.config).with_name(
                             update_decision.FILE_NAME))


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheLoginActsOnTheAnswer(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.config = self.folder.name
        self.setup = os.path.join(self.folder.name, "first-boot.json")

    def marker(self):
        return interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)

    def test_an_answered_update_is_cleared_and_the_login_goes_on(self):
        marker = self.marker()
        update_decision.record(update_decision.CONTINUE, marker, config_home=self.config)
        answer = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.CONTINUE)
        self.assertEqual(answer["line"], update_at_start.DECIDED_CONTINUE)
        self.assertFalse(interrupted_update.marker_path(self.config).exists())
        self.assertFalse(update_decision.path(self.config).exists())

    def test_a_decision_about_another_update_does_not_skip_the_question(self):
        old = dict(self.marker())
        update_decision.record(update_decision.CONTINUE, dict(old, started_at=1),
                               config_home=self.config)
        answer = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertTrue(interrupted_update.marker_path(self.config).exists())

    def test_the_login_after_the_answer_asks_the_setup_questions(self):
        marker = self.marker()
        shown = []
        first_boot_launch.main([], self.setup, config_home=self.config, running="1.0",
                               show_update=lambda update, folder: shown.append("update"),
                               show_setup=lambda argv, path: shown.append("setup") or 0)
        self.assertEqual(shown, ["update"])
        update_decision.record(update_decision.CONTINUE, marker, config_home=self.config)
        shown.clear()
        code = first_boot_launch.main([], self.setup, config_home=self.config, running="1.0",
                                      show_update=lambda update, folder: shown.append("update"),
                                      show_setup=lambda argv, path: shown.append("setup") or 0)
        self.assertEqual(code, 0)
        self.assertEqual(shown, ["setup"])

    def test_a_recorded_answer_survives_a_restart_of_the_check(self):
        marker = self.marker()
        update_decision.record(update_decision.CONTINUE, marker, config_home=self.config)
        first = update_at_start.check(running="1.0", config_home=self.config)
        second = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(first["action"], update_at_start.CONTINUE)
        self.assertEqual(second["action"], update_at_start.CONTINUE)
        self.assertFalse(update_decision.path(self.config).exists())


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheButtonAndTheNextLoginWorkTogether(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication(["abo-rawya-tests"])
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.config = self.folder.name
        self.marker = interrupted_update.begin("1.0", "1.1", SNAPSHOT,
                                               config_home=self.config)

    def test_pressing_continue_records_the_answer_the_next_login_reads(self):
        import update_decision_window
        answer = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.ASK)
        window = update_decision_window.build(
            answer, language="ar",
            on_continue=lambda: update_decision.record(update_decision.CONTINUE,
                                                       answer["marker"], self.config))
        self.addCleanup(window.close)
        window.continue_button.click()
        after = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(after["action"], update_at_start.CONTINUE)
        self.assertFalse(interrupted_update.marker_path(self.config).exists())


if __name__ == "__main__":
    unittest.main()
