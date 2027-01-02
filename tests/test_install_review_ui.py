"""The review screen draws the answer it was given, and its button follows it."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

try:  # a review job without Qt skips this module instead of failing it
    from PyQt6.QtWidgets import QApplication  # noqa: E402
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest("PyQt6 is required for this module: {}".format(exc))

import install_review_ui  # noqa: E402

app = QApplication.instance() or QApplication([])

ALLOWED = {
    "device": "/dev/sda", "action": "partition", "profile_name": "أحمد",
    "package_count": 14, "external_requirements": [],
    "preflight": {"verdict": "ready", "line": "التجهيز تمام.", "blocking": []},
    "readiness": {"state": "ready", "line": "أحمد جاهز: ١٤ حزمة.", "blockers": [], "warnings": []},
    "guard": {"allowed": True, "line": "الكتابة مسموحة: القرص اتسمى وكلمة المالك موجودة."},
    "refused_by": [], "may_write": True, "line": "جاهز للكتابة على /dev/sda.",
}
REFUSED = {
    "device": "/dev/sda", "action": "partition", "profile_name": "أحمد",
    "package_count": 14, "external_requirements": [],
    "preflight": {"verdict": "blocked", "line": "البطارية أقل من ٤٠٪.", "blocking": ["battery"]},
    "readiness": {"state": "ready", "line": "أحمد جاهز: ١٤ حزمة.", "blockers": [], "warnings": []},
    "guard": {"allowed": False, "line": "العملية دي محتاجة كلمة المالك بنفس الصيغة."},
    "refused_by": ["preflight", "guard"], "may_write": False,
    "line": "مفيش كتابة على /dev/sda: التجهيز، حارس القرص قالوا لأ.",
}


class TheScreenFollowsTheReview(unittest.TestCase):
    def screen(self, review, **kwargs):
        return install_review_ui.build(review, language="ar", **kwargs)

    def test_the_device_and_the_action_are_on_the_screen(self):
        screen = self.screen(ALLOWED)
        self.assertIn("/dev/sda", screen.disk.text())
        self.assertIn("تقسيم", screen.disk.text())

    def test_each_owner_keeps_its_own_sentence(self):
        screen = self.screen(REFUSED)
        self.assertEqual(screen.owners["preflight"].text(), REFUSED["preflight"]["line"])
        self.assertEqual(screen.owners["guard"].text(), REFUSED["guard"]["line"])
        self.assertEqual(screen.owners["readiness"].text(), REFUSED["readiness"]["line"])

    def test_the_screen_never_words_an_answer_itself(self):
        # A doctored review the owners would never produce: whatever it says is what
        # the screen shows, which proves the screen reads the answer back.
        doctored = dict(ALLOWED)
        doctored["preflight"] = {"verdict": "ready", "line": "سطر مش من التجهيز", "blocking": []}
        screen = self.screen(doctored)
        self.assertEqual(screen.owners["preflight"].text(), "سطر مش من التجهيز")

    def test_the_write_button_is_a_button_only_when_the_review_allows_it(self):
        allowed = self.screen(ALLOWED)
        refused = self.screen(REFUSED)
        self.assertTrue(allowed.write_button.isEnabled())
        self.assertFalse(refused.write_button.isEnabled())

    def test_a_refused_screen_names_who_said_no(self):
        screen = self.screen(REFUSED)
        self.assertIn("التجهيز", screen.verdict.text())
        self.assertIn("حارس القرص", screen.verdict.text())

    def test_pressing_write_on_a_refused_screen_does_nothing(self):
        called = []
        screen = self.screen(REFUSED, on_write=lambda: called.append(True))
        screen.write()
        self.assertEqual(called, [])

    def test_pressing_write_when_allowed_asks_the_caller_to_write(self):
        called = []
        screen = self.screen(ALLOWED, on_write=lambda: called.append(True))
        screen.write()
        self.assertEqual(called, [True])

    def test_a_review_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            install_review_ui.build(["not a review"])


if __name__ == "__main__":
    unittest.main()
