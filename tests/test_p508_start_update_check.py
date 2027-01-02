"""An update that never finished is settled before the first start asks anything."""
import os
import sys
import tempfile
import unittest
from unittest import mock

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

FILES = {"etc/hosts": {"size": 3, "sha256": "b" * 64}}
RECORD = snapshot_verify.record("before the update", "2026-12-29T04:00:00Z", FILES)
SNAPSHOT = dict(RECORD, verified=True, digest=RECORD["manifest"], version="1.0")

try:
    from PyQt6.QtWidgets import QApplication
    HAVE_QT = True
except ModuleNotFoundError:
    HAVE_QT = False


def configured(path):
    """A machine that already answered every setup question."""
    setup = first_boot.Setup()
    for step, value in (("language", "ar"), ("region", "Africa/Cairo"),
                        ("keyboard", "ar"), ("network", "wifi"),
                        ("account", {"set": True}),
                        ("privacy", {"telemetry": False, "crash_reports": False}),
                        ("engine", {"choice": "cloudflare"})):
        setup.answer(step, value)
    first_boot_gate.finish(setup, path)
    return path


class TheCheckComesFirst(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.config = self.folder.name
        self.setup = os.path.join(self.folder.name, "first-boot.json")

    def marker(self):
        return interrupted_update.marker_path(self.config)

    def test_no_marker_means_the_start_goes_on_unchanged(self):
        answer = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.CONTINUE)
        self.assertEqual(answer["state"], interrupted_update.QUIET)
        self.assertFalse(answer["cleared"])

    def test_a_finished_update_is_cleared_and_not_reported(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        answer = update_at_start.check(running="1.1", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.CONTINUE)
        self.assertEqual(answer["state"], interrupted_update.FINISHED)
        self.assertTrue(answer["cleared"])
        self.assertFalse(self.marker().exists())

    def test_an_unfinished_update_with_a_matching_snapshot_asks_the_owner(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        answer = update_at_start.check(running="1.0", config_home=self.config,
                                       actual_snapshot=FILES)
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertEqual(answer["state"], interrupted_update.INTERRUPTED)
        self.assertTrue(answer["answer"]["snapshot_ok"])
        self.assertEqual(answer["options"], update_at_start.ROLLBACK_OR_CONTINUE)
        self.assertTrue(self.marker().exists(), "the marker is the owner's to clear")

    def test_a_snapshot_that_does_not_match_is_never_rolled_back_on(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        other = {"etc/hosts": {"size": 9, "sha256": "c" * 64}}
        answer = update_at_start.check(running="1.0", config_home=self.config,
                                       actual_snapshot=other)
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertFalse(answer["answer"]["snapshot_ok"])
        self.assertIn("قرار المالك", answer["line"])

    def test_a_version_that_matches_neither_side_is_unknown_and_asks(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        answer = update_at_start.check(running="2.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertEqual(answer["state"], interrupted_update.UNKNOWN)

    def test_an_unreadable_marker_asks_and_is_not_thrown_away(self):
        path = self.marker()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{ not json", encoding="utf-8")
        answer = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertEqual(answer["state"], interrupted_update.UNKNOWN)
        self.assertTrue(path.exists())

    def test_a_marker_without_a_running_version_asks_instead_of_guessing(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        answer = update_at_start.check(config_home=self.config, environ={})
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertEqual(answer["line"], update_at_start.NO_VERSION)

    def test_the_running_version_comes_from_the_login_session(self):
        self.assertEqual(update_at_start.running_version({"ABO_RAWYA_VERSION": " 1.4 "}),
                         "1.4")
        self.assertIsNone(update_at_start.running_version({}))
        self.assertIsNone(update_at_start.running_version({"ABO_RAWYA_VERSION": "   "}))

    def test_a_check_that_raises_asks_and_does_not_take_the_login_down(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        with mock.patch.object(interrupted_update, "verdict",
                               side_effect=RuntimeError("boom")):
            answer = update_at_start.check(running="1.0", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.ASK)
        self.assertEqual(answer["state"], interrupted_update.UNKNOWN)
        self.assertEqual(answer["line"], update_at_start.CHECK_FAILED)
        self.assertIn("boom", answer["reason"])

    def test_a_marker_that_will_not_clear_does_not_stop_the_start(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        with mock.patch.object(interrupted_update, "clear",
                               side_effect=OSError("read only")):
            answer = update_at_start.check(running="1.1", config_home=self.config)
        self.assertEqual(answer["action"], update_at_start.CONTINUE)
        self.assertEqual(answer["line"], update_at_start.MARKER_STUCK)


class TheLoginActsOnIt(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.config = self.folder.name
        self.setup = os.path.join(self.folder.name, "first-boot.json")
        self.shown = []

    def shown_update(self, update):
        self.shown.append(("update", update))

    def shown_setup(self, argv, path):
        self.shown.append(("setup", path))
        return 0

    def run_login(self, **kwargs):
        return first_boot_launch.main([], self.setup, config_home=self.config,
                                      show_update=self.shown_update,
                                      show_setup=self.shown_setup, **kwargs)

    def kinds(self):
        return [kind for kind, _ in self.shown]

    def test_a_finished_update_is_cleared_and_the_setup_is_shown(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        code = self.run_login(running="1.1")
        self.assertEqual(code, 0)
        self.assertFalse(interrupted_update.marker_path(self.config).exists())
        self.assertEqual(self.kinds(), ["setup"])

    def test_an_unfinished_update_is_shown_before_any_setup_question(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        code = self.run_login(running="1.0", actual_snapshot=FILES)
        self.assertEqual(code, 0)
        self.assertEqual(self.kinds(), ["update"])
        update = self.shown[0][1]
        self.assertEqual(update["state"], interrupted_update.INTERRUPTED)
        self.assertEqual(update["options"], update_at_start.ROLLBACK_OR_CONTINUE)

    def test_an_unknown_update_is_shown_as_needing_a_decision(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        code = self.run_login(running="3.0")
        self.assertEqual(code, 0)
        self.assertEqual(self.kinds(), ["update"])
        self.assertEqual(self.shown[0][1]["state"], interrupted_update.UNKNOWN)
        self.assertTrue(self.shown[0][1]["line"])

    def test_a_check_that_raises_still_lets_the_login_through(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        with mock.patch.object(interrupted_update, "verdict",
                               side_effect=RuntimeError("boom")):
            code = self.run_login(running="1.0")
        self.assertEqual(code, 0)
        self.assertEqual(self.kinds(), ["update"])
        self.assertEqual(self.shown[0][1]["line"], update_at_start.CHECK_FAILED)

    def test_a_configured_machine_with_no_marker_opens_nothing(self):
        configured(self.setup)
        code = self.run_login(running="1.0")
        self.assertEqual(code, 0)
        self.assertEqual(self.shown, [])

    def test_plan_puts_the_update_before_the_questions(self):
        interrupted_update.begin("1.0", "1.1", SNAPSHOT, config_home=self.config)
        decision = first_boot_launch.plan(self.setup, config_home=self.config,
                                          running="1.0")
        self.assertTrue(decision["decision"])
        self.assertFalse(decision["ask"])
        self.assertEqual(decision["line"], first_boot_launch.DECISION)

    def test_plan_asks_the_setup_when_no_update_is_waiting(self):
        decision = first_boot_launch.plan(self.setup, config_home=self.config,
                                          running="1.0")
        self.assertFalse(decision["decision"])
        self.assertTrue(decision["ask"])
        self.assertEqual(decision["line"], first_boot_launch.ASK)


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheWindowSaysWhatHappened(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication(["abo-rawya-tests"])

    def answer(self, state, options):
        return {"action": update_at_start.ASK, "state": state,
                "line": "التحديث ماخلصش والنسخة الشغالة 1.0؛ محتاج قرار المالك.",
                "options": options, "cleared": False, "answer": {}}

    def test_an_unfinished_update_gets_its_own_title_and_both_options(self):
        import update_decision_window
        window = update_decision_window.build(
            self.answer(interrupted_update.INTERRUPTED, update_at_start.ROLLBACK_OR_CONTINUE),
            language="ar")
        self.addCleanup(window.close)
        self.assertEqual(window.title_label.text(), update_decision_window.TITLE_INTERRUPTED)
        self.assertEqual(len(window.option_labels), 2)
        self.assertEqual([label.text() for label in window.option_labels],
                         ["• " + text for text in update_at_start.ROLLBACK_OR_CONTINUE])
        self.assertTrue(window.line_label.text())
        self.assertEqual(window.close_button.text(), update_decision_window.CLOSE)

    def test_an_unknown_update_is_not_titled_as_an_unfinished_one(self):
        import update_decision_window
        window = update_decision_window.build(
            self.answer(interrupted_update.UNKNOWN, update_at_start.REVIEW_THEN_CHOOSE),
            language="ar")
        self.addCleanup(window.close)
        self.assertEqual(window.title_label.text(), update_decision_window.TITLE_UNKNOWN)
        self.assertNotEqual(window.title_label.text(),
                            update_decision_window.TITLE_INTERRUPTED)

    def test_the_window_never_offers_a_rollback_button(self):
        import update_decision_window
        from PyQt6.QtWidgets import QPushButton
        window = update_decision_window.build(
            self.answer(interrupted_update.INTERRUPTED, update_at_start.ROLLBACK_OR_CONTINUE),
            language="ar")
        self.addCleanup(window.close)
        buttons = window.findChildren(QPushButton)
        self.assertEqual([button.text() for button in buttons],
                         [update_decision_window.CLOSE])


if __name__ == "__main__":
    unittest.main()
