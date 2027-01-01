"""The programs page reads the machine through a runner the test supplies."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import programs_page  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication, QPushButton, QScrollArea
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

app = QApplication.instance() or QApplication([])

INSTALLED = """bash:
  Installed: 5.2.15-2
  Candidate: 5.2.15-2
"""

AVAILABLE = """gimp:
  Installed: (none)
  Candidate: 2.10.34-1
"""

MISSING = """nothing:
  Installed: (none)
  Candidate: (none)
"""


def runner_for(answers):
    """A runner that answers from a table instead of from the machine."""
    def runner(argv):
        name = argv[-1]
        if name in answers:
            return answers[name]
        return 0, "", ""
    return runner


class Reading(unittest.TestCase):
    def test_the_page_asks_the_runner_once_per_program(self):
        asked = []

        def runner(argv):
            asked.append(argv[-1])
            return 0, INSTALLED, ""

        programs_page.screen_for(["bash", "bash"], runner=runner)
        self.assertEqual(asked, ["bash"])

    def test_the_states_come_from_the_machine_and_the_words_from_the_view_model(self):
        runner = runner_for({"bash": (0, INSTALLED, ""), "gimp": (0, AVAILABLE, ""),
                             "nothing": (0, MISSING, "")})
        screen = programs_page.screen_for(["bash", "gimp", "nothing"], runner=runner)
        self.assertEqual(screen["header"], "3 programs — 1 installed — 1 available — 1 not installed")
        self.assertEqual([r["state"] for r in screen["rows"]],
                         ["installed", "available", "missing"])

    def test_a_runner_that_fails_leaves_every_program_unknown_not_missing(self):
        def runner(argv):
            return 1, "", "no apt here"

        # Both readers fail here: the cache and dpkg. Only then is the answer unknown.
        screen = programs_page.screen_for(["bash", "gimp"], runner=runner,
                                          fallback=lambda argv: (1, "", "no dpkg"))
        self.assertEqual([r["state"] for r in screen["rows"]], ["unknown", "unknown"])
        self.assertIn("unknown", screen["header"])
        self.assertIn("reason", screen["rows"][0])

    def test_dpkg_answers_when_the_cache_cannot(self):
        screen = programs_page.screen_for(
            ["bash"], runner=lambda argv: (1, "", "no cache"),
            fallback=lambda argv: (0, "install ok installed", ""))
        self.assertEqual(screen["rows"][0]["state"], "installed")
        self.assertEqual(screen["rows"][0]["source"], "dpkg")

    def test_a_machine_that_cannot_run_the_command_at_all_is_unknown(self):
        code, out, err = programs_page.machine_runner(["/nonexistent/apt-cache", "policy", "bash"])
        self.assertEqual(code, 1)
        self.assertTrue(err)


class Page(unittest.TestCase):
    def test_the_page_is_a_scroll_area_holding_the_screen(self):
        runner = runner_for({"bash": (0, INSTALLED, "")})
        area = programs_page.build(["bash"], runner=runner, language="en")
        self.assertIsInstance(area, QScrollArea)
        self.assertEqual(area.page.header.text(), "1 program — 1 installed")

    def test_the_page_holds_no_button(self):
        runner = runner_for({"bash": (0, INSTALLED, "")})
        self.assertEqual(programs_page.build(["bash"], runner=runner,
                                             language="en").findChildren(QPushButton), [])

    def test_the_theme_is_applied_when_one_is_given(self):
        import themes
        runner = runner_for({"bash": (0, INSTALLED, "")})
        area = programs_page.build(["bash"], theme=themes.AURORA, runner=runner, language="en")
        self.assertIn("background", area.page.styleSheet())

    def test_no_names_is_an_empty_screen_not_an_error(self):
        area = programs_page.build([], runner=runner_for({}), language="en")
        self.assertEqual(area.page.header.text(), "0 programs")
        self.assertEqual(area.page.rows, [])


class Language(unittest.TestCase):
    """A page opened in an Arabic window answers in Arabic, not in English."""

    def test_the_words_follow_the_language_it_is_given(self):
        runner = runner_for({"bash": (0, INSTALLED, "")})
        area = programs_page.build(["bash"], runner=runner, language="ar")
        self.assertEqual(area.page.header.text(), "البرامج: ١ — مثبّتة: ١")
        self.assertEqual(area.page.rows[0].state_label.text(), "مثبّت")

    def test_without_a_language_it_asks_the_one_module_that_owns_it(self):
        # Not a second opinion about the language: the page reads the owner.
        import localization
        runner = runner_for({"bash": (0, INSTALLED, "")})
        asked = []
        real = localization.load_language

        def fake():
            asked.append(True)
            return "ar"

        localization.load_language = fake
        try:
            area = programs_page.build(["bash"], runner=runner)
        finally:
            localization.load_language = real
        self.assertEqual(asked, [True])
        self.assertEqual(area.page.rows[0].state_label.text(), "مثبّت")

    def test_the_shell_hands_the_page_the_window_language(self):
        import hub_shell
        seen = {}
        import programs_page as page
        real = page.build

        def fake(names, theme=None, runner=None, language=None):
            seen["language"] = language
            return real(names, theme=theme, runner=runner, language=language)

        page.build = fake
        try:
            hub_shell.programs_page()
        finally:
            page.build = real
        self.assertEqual(seen["language"], hub_shell.current_language())


if __name__ == "__main__":
    unittest.main()
