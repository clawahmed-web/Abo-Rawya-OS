"""The update screen shows the six steps, their state, and the reason it stopped."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import update_page  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # pragma: no cover - a runner without Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import update_ui  # noqa: E402


def page(may_run, steps=None, line="سطر", word=""):
    steps = steps or [{"index": index + 1, "phase": phase, "text": "خطوة {}".format(index + 1),
                       "state": update_page.WAITING, "note": ""}
                      for index, phase in enumerate(update_page.STEP_PHASES)]
    return {"may_run": may_run, "line": line, "steps": steps, "word_text": word}


class TheScreenDrawsTheAnswer(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication(["abo-rawya-tests"])

    def test_the_six_steps_are_drawn_with_their_state(self):
        window = update_ui.build(page(True), language="ar")
        self.addCleanup(window.close)
        self.assertEqual(len(window.step_rows), 6)
        self.assertEqual([row["badge"].text() for row in window.step_rows],
                         [update_ui.STATE_WORDS[update_page.WAITING]] * 6)

    def test_a_running_step_does_not_look_like_a_done_one(self):
        steps = [{"index": 1, "phase": "snapshot", "text": "خطوة", "state": update_page.DONE, "note": ""},
                 {"index": 2, "phase": "staging", "text": "خطوة", "state": update_page.RUNNING, "note": ""},
                 {"index": 3, "phase": "digests", "text": "خطوة", "state": update_page.WAITING, "note": ""}]
        window = update_ui.build(page(True, steps), language="ar")
        self.addCleanup(window.close)
        words = [row["badge"].text() for row in window.step_rows]
        self.assertEqual(words, ["تم", "جاري", "مستني"])
        self.assertEqual(len(set(words)), 3, "each state has its own word")
        styles = [row["badge"].styleSheet() for row in window.step_rows]
        self.assertEqual(len(set(styles)), 3, "and its own colour")

    def test_a_refused_page_shows_the_whole_refusal_and_disables_the_run(self):
        window = update_ui.build(page(False, line="مرفوض من update_transaction: المساحة مش كافية"),
                                 language="ar")
        self.addCleanup(window.close)
        self.assertIn("update_transaction", window.verdict_label.text())
        self.assertIn("المساحة", window.verdict_label.text())
        self.assertFalse(window.run_button.isEnabled())

    def test_a_ready_page_enables_the_run_and_the_word_is_what_the_button_sends(self):
        seen = []
        window = update_ui.build(page(True), language="ar",
                                 on_run=lambda word: seen.append(word))
        self.addCleanup(window.close)
        self.assertTrue(window.run_button.isEnabled())
        window.word_field.setText("1.1")
        window.run_button.click()
        self.assertEqual(seen, ["1.1"])

    def test_every_state_has_a_word_of_its_own(self):
        states = (update_page.DONE, update_page.RUNNING, update_page.WAITING,
                  update_page.FAILED, update_page.REFUSED, update_page.SKIPPED)
        words = [update_ui.STATE_WORDS[state] for state in states]
        self.assertEqual(len(set(words)), len(states))


if __name__ == "__main__":
    unittest.main()
