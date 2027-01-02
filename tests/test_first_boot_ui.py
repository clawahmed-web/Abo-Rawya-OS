"""The first-boot screen says one question at a time, and never asks for a password."""
import os
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import first_boot  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication, QLineEdit
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import first_boot_ui  # noqa: E402
import first_boot_view  # noqa: E402

app = QApplication.instance() or QApplication([])


class Words(unittest.TestCase):
    def test_a_language_is_one_of_the_two_it_has(self):
        self.assertEqual(first_boot_view.words("ar")["title"], "أول تشغيل")
        with self.assertRaises(ValueError):
            first_boot_view.words("fr")

    def test_every_step_the_setup_has_is_a_question_the_screen_can_ask(self):
        for step in first_boot_view.STEP_ORDER:
            for language in first_boot_view.LABELS:
                self.assertTrue(first_boot_view.words(language)["questions"][step].strip())

    def test_the_options_are_the_answers_the_setup_accepts(self):
        for step, values in (("language", first_boot.LANGUAGES),
                             ("keyboard", first_boot.KEYBOARDS),
                             ("network", first_boot.NETWORK)):
            offered = [value for value, _label in first_boot_view.options(step, "en")]
            self.assertEqual(offered, list(values))

    def test_a_screen_needs_the_setup_that_owns_the_questions(self):
        with self.assertRaises(ValueError):
            first_boot_view.screen({"language": "ar"}, "en")


class Screen(unittest.TestCase):
    def test_the_first_question_is_the_language_and_the_progress_says_so(self):
        screen = first_boot_view.screen(first_boot.Setup(), "en")
        self.assertEqual(screen["step"], "language")
        self.assertEqual(screen["progress"], "Step 1 of 7")
        self.assertEqual(screen["question"], "Which language should the system speak?")

    def test_the_screen_says_it_never_asks_for_a_password(self):
        screen = first_boot_view.screen(first_boot.Setup(), "en")
        self.assertIn("never asks for a password", screen["note"])

    def test_the_engine_step_says_it_is_not_ready(self):
        setup = first_boot.Setup({"language": "ar", "region": "Africa/Cairo",
                                  "keyboard": "ar", "network": "wifi",
                                  "account": {"set": True},
                                  "privacy": {"telemetry": False, "crash_reports": False}})
        screen = first_boot_view.screen(setup, "ar")
        self.assertEqual(screen["step"], "engine")
        self.assertIn("مفاتيح", screen["note"])

    def test_a_finished_setup_shows_the_answers_as_rows(self):
        setup = first_boot.Setup({"language": "ar", "region": "Africa/Cairo",
                                  "keyboard": "ar", "network": "wired",
                                  "account": {"set": True},
                                  "privacy": {"telemetry": False, "crash_reports": True},
                                  "engine": {"choice": "local"}})
        screen = first_boot_view.screen(setup, "ar")
        self.assertTrue(screen["finished"])
        labels = [row["label"] for row in screen["rows"]]
        self.assertEqual(labels[0], "اللغة")
        values = {row["label"]: row["value"] for row in screen["rows"]}
        self.assertEqual(values["اللغة"], "ar")
        self.assertEqual(values["كلمة السر منك"], "أيوه")
        self.assertEqual(values["تقارير الأعطال"], "أيوه")
        self.assertEqual(values["أرقام الاستخدام"], "لأ")

    def test_an_unanswered_value_is_not_drawn_as_an_empty_row(self):
        rows = first_boot_view.summary_rows({"language": "", "region": "Africa/Cairo"}, "en")
        values = {row["label"]: row["value"] for row in rows}
        self.assertEqual(values["Language"], "Not set")
        self.assertEqual(values["Time zone"], "Africa/Cairo")

    def test_a_refusal_names_the_steps_still_owed(self):
        result = first_boot.Setup().finish()
        self.assertIn("language", first_boot_view.refused(result, "en"))
        self.assertEqual(first_boot_view.refused({"finished": True, "missing": []}, "en"), "")


class Page(unittest.TestCase):
    def setUp(self):
        self.setup = first_boot.Setup()
        self.page = first_boot_ui.build(self.setup, language="en")

    def test_it_opens_on_the_first_question(self):
        self.assertEqual(self.page.title.text(), "First start")
        self.assertEqual(self.page.progress.text(), "Step 1 of 7")
        self.assertEqual(sorted(self.page.controls), ["ar", "en"])

    def test_there_is_no_password_field_anywhere(self):
        # The owner's rule: setup never asks for a password and never keeps one.
        fields = self.page.findChildren(QLineEdit)
        for step in first_boot_view.STEP_ORDER:
            self.page.answer({"language": "ar", "region": "Africa/Cairo",
                              "keyboard": "ar", "network": "wifi",
                              "account": {"set": True},
                              "privacy": {"telemetry": False, "crash_reports": False},
                              "engine": {"choice": "local"}}.get(step))
            fields += self.page.findChildren(QLineEdit)
        for field in fields:
            self.assertNotIn("pass", (field.placeholderText() or "").lower())
            self.assertEqual(field.echoMode(), QLineEdit.EchoMode.Normal)

    def test_answering_moves_to_the_next_question(self):
        self.page.answer("ar")
        self.assertEqual(self.setup.answers["language"], "ar")
        self.assertEqual(self.page.screen["step"], "region")

    def test_a_region_that_is_not_a_time_zone_is_refused_on_the_screen(self):
        self.page.answer("ar")
        self.page.controls["field"].setText("not a zone")
        self.page.advance()
        self.assertTrue(self.page.message.text())
        self.assertEqual(self.setup.answers.get("region"), None)

    def test_the_account_step_records_only_that_a_password_was_set(self):
        self.page.answer("ar")
        self.page.controls["field"].setText("Africa/Cairo")
        self.page.advance()
        self.page.answer("ar")
        self.page.answer("wifi")
        self.assertEqual(self.page.screen["step"], "account")
        self.page.answer("set")
        self.assertEqual(self.setup.answers["account"], {"set": True})

    def test_finishing_early_says_what_is_still_owed(self):
        self.page.answer("ar")
        self.page.advance()
        self.assertIn("region", self.page.message.text())

    def test_the_page_speaks_arabic(self):
        page = first_boot_ui.build(first_boot.Setup(), language="ar")
        self.assertEqual(page.title.text(), "أول تشغيل")
        self.assertEqual(page.next_button.text(), "التالي")


if __name__ == "__main__":
    unittest.main()


def test_the_centered_window_keeps_the_questions_in_a_readable_column():
    """A question on a wide window is a column, not a corner of empty glass."""
    setup = first_boot.Setup({})
    column = first_boot_ui.build(setup, center=True)
    page = column.page
    assert isinstance(page, first_boot_ui.FirstBootPage)
    assert page.maximumWidth() == first_boot_ui.MAX_COLUMN_WIDTH
    assert page.maximumWidth() < 1000
    # The page the window gets is the page that owns the questions, not a copy.
    assert page.setup is setup


def test_without_centering_the_page_is_the_page():
    """The old shape still comes back as it was: the wrapper is opt-in."""
    setup = first_boot.Setup({})
    page = first_boot_ui.build(setup)
    assert isinstance(page, first_boot_ui.FirstBootPage)
