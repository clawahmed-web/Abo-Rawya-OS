"""The installer window draws the flow it is given and asks the owner for each answer."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

try:  # a review job without Qt skips this module instead of failing it
    from PyQt6.QtWidgets import QApplication, QPushButton  # noqa: E402
except ImportError as exc:  # pragma: no cover
    raise unittest.SkipTest("PyQt6 is required for this module: {}".format(exc))

import install_flow  # noqa: E402
import install_window  # noqa: E402

app = QApplication.instance() or QApplication([])

INVENTORY = [
    {"path": "/dev/nvme0n1", "size_bytes": 500_000_000_000, "protected": False},
    {"path": "/dev/sda", "size_bytes": 250_000_000_000, "protected": True},
]
PROFILE = {"schema_version": 1, "name": "أحمد", "language": "ar",
           "selection": ["everyday"], "created_at": 1767225600}
STORAGE = {"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]}
DRIVERS = {"device_count": 4, "unbound_count": 0, "unbound": []}
PREFLIGHT = {"power": {"source": "ac", "battery_percent": 100},
             "storage": {"free_bytes": 900_000_000_000, "required_bytes": 32_000_000_000},
             "backup": {"verified": True, "age_days": 1},
             "firmware": {"mode": "uefi", "secure_boot": False}}
REQUEST = {"action": "partition", "device": "/dev/nvme0n1", "chosen_device": "/dev/nvme0n1",
           "system_disk": False, "other_system": False,
           "words": "أفهم إن التقسيم بيغيّر القرص"}


def flow(**changes):
    parts = {"inventory": list(INVENTORY), "request": dict(REQUEST),
             "profile_document": dict(PROFILE), "preflight_state": dict(PREFLIGHT),
             "storage_summary": dict(STORAGE), "driver_summary": dict(DRIVERS),
             "language": "ar"}
    for key, value in changes.items():
        parts[key] = value
    return install_flow.build(**parts)


def window(report, **kwargs):
    return install_window.build(report, inventory=INVENTORY, language="ar", **kwargs)


def buttons(widget):
    return [b.text() for b in widget.body.findChildren(QPushButton)]


class TheWindowFollowsTheFlow(unittest.TestCase):
    def test_the_three_steps_are_drawn_with_where_each_one_stands(self):
        request = dict(REQUEST)
        request.pop("chosen_device")
        screen = window(flow(request=request))
        self.assertIn("اختيار القرص — دلوقتي", screen.steps["disk"].text())
        self.assertIn("المراجعة قبل الكتابة — بعدها", screen.steps["review"].text())

    def test_the_disk_step_shows_every_disk_and_protects_the_protected_one(self):
        request = dict(REQUEST)
        request.pop("chosen_device")
        screen = window(flow(request=request))
        self.assertIn("/dev/nvme0n1", _labels(screen))
        self.assertIn("/dev/sda", _labels(screen))
        self.assertIn("محمي — عليه النظام أو قرص مركّب", _labels(screen))
        # One button for the usable disk, none for the protected one.
        self.assertEqual(buttons(screen), ["اختار"])

    def test_choosing_a_disk_tells_the_caller_which_one(self):
        chosen = []
        request = dict(REQUEST)
        request.pop("chosen_device")
        screen = window(flow(request=request), on_choose_disk=chosen.append)
        screen.choose_disk("/dev/nvme0n1")
        self.assertEqual(chosen, ["/dev/nvme0n1"])

    def test_the_profile_step_offers_the_profiles_and_names_the_one_chosen(self):
        picked = []
        screen = window(flow(profile_document=None), on_choose_profile=picked.append)
        self.assertTrue(any("الاستخدام اليومي" in text for text in buttons(screen)))
        screen.choose_profile("everyday")
        self.assertEqual(picked, ["everyday"])

    def test_the_review_step_holds_the_review_screen(self):
        screen = window(flow())
        self.assertIsNotNone(screen.review_screen)
        self.assertTrue(screen.write_button.isEnabled())

    def test_the_review_inside_the_window_does_not_draw_a_second_pair_of_buttons(self):
        screen = window(flow())
        self.assertFalse(screen.review_screen.write_button.isVisible())
        self.assertFalse(screen.review_screen.cancel_button.isVisible())
        self.assertTrue(screen.write_button.isEnabled())

    def test_the_write_button_is_off_until_the_flow_is_finished(self):
        request = dict(REQUEST)
        request.pop("chosen_device")
        screen = window(flow(request=request))
        self.assertFalse(screen.write_button.isEnabled())

    def test_pressing_write_before_the_end_does_nothing(self):
        called = []
        request = dict(REQUEST)
        request.pop("chosen_device")
        screen = window(flow(request=request), on_write=lambda: called.append(True))
        screen.write()
        self.assertEqual(called, [])

    def test_pressing_write_at_the_end_asks_the_owner_to_confirm_first(self):
        # p534 put a warning between the review and the disk: Write asks for the
        # owner's own confirmation on a screen that names the disk, and only the
        # confirmation reaches the caller.
        called = []
        screen = window(flow(), on_write=lambda plan: called.append(plan))
        answer = screen.write()
        self.assertTrue(answer["awaiting_confirmation"])
        self.assertEqual(called, [])
        screen.confirm_field.setText("/dev/nvme0n1")
        screen.confirm_write()
        self.assertEqual(len(called), 1)
        self.assertEqual(called[0]["device"], "/dev/nvme0n1")

    def test_a_flow_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            install_window.build(["not a flow"])


def _labels(screen):
    from PyQt6.QtWidgets import QLabel
    return [label.text() for label in screen.body.findChildren(QLabel)]


if __name__ == "__main__":
    unittest.main()
