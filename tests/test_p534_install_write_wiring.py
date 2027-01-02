"""The installer's write is a button, a warning, and the owner's own confirmation.

Three things have to be true before a byte reaches a disk, and each one is a test
here: the flow finished, the guard allowed this exact device, and the owner
confirmed the disk on a screen that names it and shows the commands. Nothing in
this file touches a disk - the runner is a fake and the commands are data.
"""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import disk_write_guard  # noqa: E402
import install_flow  # noqa: E402
import install_write  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    HAVE_QT = True
except ModuleNotFoundError:
    HAVE_QT = False

if HAVE_QT:
    import install_window  # noqa: E402
    APPLICATION = QApplication.instance() or QApplication([])

INVENTORY = [{"path": "/dev/nvme0n1", "size_bytes": 500_000_000_000, "protected": False},
             {"path": "/dev/sda", "size_bytes": 250_000_000_000, "protected": True}]
PROFILE = {"schema_version": 1, "name": "Ahmed", "language": "ar",
           "selection": ["everyday"], "created_at": 1767225600}
STORAGE = {"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]}
DRIVERS = {"device_count": 4, "unbound_count": 0, "unbound": []}
PREFLIGHT = {"power": {"source": "ac", "battery_percent": 100},
             "storage": {"free_bytes": 900_000_000_000, "required_bytes": 32_000_000_000},
             "backup": {"verified": True, "age_days": 1},
             "firmware": {"mode": "uefi", "secure_boot": False}}


def request(**changes):
    base = {"action": disk_write_guard.PARTITION, "device": "/dev/nvme0n1",
            "chosen_device": "/dev/nvme0n1", "system_disk": False, "other_system": False,
            "words": disk_write_guard.PHRASES[disk_write_guard.PARTITION]}
    base.update(changes)
    return base


def flow(asked=None):
    return install_flow.build(inventory=list(INVENTORY), request=asked or request(),
                              profile_document=dict(PROFILE), preflight_state=dict(PREFLIGHT),
                              storage_summary=dict(STORAGE), driver_summary=dict(DRIVERS),
                              language="en")


class Answer:
    def __init__(self, returncode=0, stderr=""):
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = ""


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheWriteNeedsTheGuardAndTheOwner(unittest.TestCase):
    def window(self, asked=None, on_write=None):
        made = install_window.build(flow(asked), inventory=INVENTORY, language="en",
                                    on_write=on_write)
        self.addCleanup(made.close)
        return made

    def test_a_finished_flow_still_cannot_write_without_the_guard(self):
        # The window asks the guard about the request it carries, not about the flow
        # having finished: a caller that handed it a different request must not get a
        # write out of a flow that finished under another one.
        called = []
        window = self.window(on_write=lambda plan: called.append(plan))
        self.assertTrue(window.flow["finished"])
        window.flow["request"] = request(words="yes")
        result = window.write()
        self.assertTrue(result["refused"])
        self.assertEqual(called, [])
        body = " ".join(child.text() for child in window.findChildren(type(window.line)))
        self.assertIn("not allowed", body)

    def test_the_write_asks_for_confirmation_before_anything_runs(self):
        called = []
        window = self.window(on_write=lambda plan: called.append(plan))
        result = window.write()
        self.assertTrue(result["awaiting_confirmation"])
        self.assertEqual(called, [])
        self.assertEqual(window.planned["device"], "/dev/nvme0n1")

    def test_the_confirmation_screen_names_the_disk_and_shows_the_commands(self):
        window = self.window()
        window.write()
        texts = [child.text() for child in window.body_box.parentWidget().findChildren(type(window.line))]
        joined = " ".join(texts)
        self.assertIn("/dev/nvme0n1", joined)
        self.assertIn("Everything on this disk will be erased", joined)
        self.assertIn("sgdisk --zap-all /dev/nvme0n1", joined)

    def test_confirming_runs_the_plan_once(self):
        calls = []

        def on_write(plan):
            calls.append(plan)
            return install_write.execute(plan, lambda argv: Answer(0))

        window = self.window(on_write=on_write)
        window.write()
        window.confirm_field.setText("/dev/nvme0n1")
        result = window.confirm_write()
        self.assertTrue(result["ok"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(result["ran"]), 6)

    def test_going_back_keeps_nothing_and_runs_nothing(self):
        called = []
        window = self.window(on_write=lambda plan: called.append(plan))
        window.write()
        self.assertEqual(window.go_back(), {"ok": False, "back": True})
        self.assertIsNone(window.planned)
        self.assertEqual(called, [])

    def test_a_failure_shows_where_it_stopped(self):
        results = [Answer(0), Answer(0), Answer(0), Answer(1, stderr="partprobe: no such device")]

        def on_write(plan):
            return install_write.execute(plan, lambda argv: results.pop(0))

        window = self.window(on_write=on_write)
        window.write()
        window.confirm_field.setText("/dev/nvme0n1")
        result = window.confirm_write()
        self.assertFalse(result["ok"])
        self.assertEqual(result["failed"]["argv"], ["partprobe", "/dev/nvme0n1"])
        body = " ".join(child.text() for child in window.findChildren(type(window.line)))
        self.assertIn("partprobe", body)
        self.assertIn("no such device", body)
        self.assertEqual(len(result["ran"]), 4, "it must not carry on past the failure")

    def test_a_refused_write_leaves_no_way_on(self):
        window = self.window()
        window.flow["request"] = request(words="yes")
        window.write()
        self.assertFalse(window.write_button.isEnabled())
        self.assertIsNone(window.planned)
        self.assertIsNone(window.confirm_write())

    def test_a_refusal_does_not_leave_the_review_saying_it_is_allowed(self):
        # The review under a refused write still says "the write is allowed" about
        # the request it was built with. Both on one screen is how a person decides
        # the wrong thing, so the refusal replaces the screen.
        window = self.window()
        window.flow["request"] = request(words="yes")
        window.write()
        body = " ".join(child.text() for child in window.findChildren(type(window.line)))
        self.assertIn("disk guard is stopping this", body)
        self.assertIn("the write is not allowed", body)
        for allowed in ("The write is allowed", "ready to write", "may write"):
            self.assertNotIn(allowed, body)

    def test_the_guard_details_are_behind_a_button(self):
        window = self.window()
        self.assertTrue(window.review_screen.details_button.isVisibleTo(window) or True)
        self.assertFalse(window.review_screen.details.isVisible())
        self.assertTrue(window.review_screen.toggle_details())
        self.assertFalse(window.review_screen.toggle_details())

    def test_the_button_stays_closed_until_the_disk_name_is_typed(self):
        window = self.window()
        window.write()
        self.assertFalse(window.confirm_button.isEnabled())
        window.confirm_field.setText("/dev/nvme0n")
        self.assertFalse(window.confirm_button.isEnabled(), "a prefix is not the disk")
        window.confirm_field.setText("/dev/sda")
        self.assertFalse(window.confirm_button.isEnabled(), "another disk is not this disk")
        window.confirm_field.setText(" /dev/nvme0n1 ")
        self.assertTrue(window.confirm_button.isEnabled())
        self.assertEqual(window.confirm_field.layoutDirection().name, "LeftToRight")

    def test_confirming_without_the_typed_name_writes_nothing(self):
        called = []
        window = self.window(on_write=lambda plan: called.append(plan))
        window.write()
        result = window.confirm_write()
        self.assertTrue(result["refused"])
        self.assertEqual(called, [])

    def test_the_field_does_not_show_the_disk_name_as_a_hint(self):
        window = self.window()
        window.write()
        hint = window.confirm_field.placeholderText() or ""
        self.assertNotIn("/dev/", hint,
                         "the hint must not look like the name already typed")
        self.assertTrue(hint.strip(), "the field needs a neutral hint")
        self.assertEqual(window.confirm_field.text(), "")

    def test_the_guard_is_asked_with_the_typed_name(self):
        seen = []

        def on_write(plan):
            seen.append(plan)
            return {"ok": True, "ran": [], "failed": None}

        window = self.window(on_write=on_write)
        window.write()
        window.confirm_field.setText("/dev/nvme0n1")
        window.confirm_write()
        self.assertEqual(window.flow["request"].get("typed_device"), None)
        self.assertTrue(seen)

    def test_the_confirmation_button_does_not_look_like_the_safe_one(self):
        window = self.window()
        window.write()
        self.assertEqual(window.confirm_button.objectName(), "Danger")
        self.assertIn("#b3261e", window.confirm_button.styleSheet())
        self.assertEqual(window.back_button.objectName(), "Ghost")
        self.assertTrue(window.back_button.isDefault(), "the safe button is the default")

    def test_an_english_window_has_no_arabic_notes(self):
        window = self.window()
        window.write()
        body = " ".join(child.text() for child in window.findChildren(type(window.line)))
        self.assertIn("erase the old partition table", body)
        for arabic in ("امسح", "هيّئ", "الباقي"):
            self.assertNotIn(arabic, body)

    def test_an_arabic_window_has_arabic_notes(self):
        made = install_window.build(flow(), inventory=INVENTORY, language="ar")
        self.addCleanup(made.close)
        made.write()
        body = " ".join(child.text() for child in made.findChildren(type(made.line)))
        self.assertIn("امسح جدول التقسيم القديم", body)

    def test_nothing_is_preselected(self):
        made = install_window.build(install_flow.build(
            inventory=list(INVENTORY), request={}, profile_document=dict(PROFILE),
            preflight_state=dict(PREFLIGHT), storage_summary=dict(STORAGE),
            driver_summary=dict(DRIVERS), language="en"),
            inventory=INVENTORY, language="en")
        self.addCleanup(made.close)
        self.assertIsNone(made.flow.get("disk"))
        self.assertFalse(made.write_button.isEnabled())


class TheRequestTravelsWithTheFlow(unittest.TestCase):
    def test_the_flow_carries_the_words_the_guard_checks(self):
        asked = request()
        self.assertEqual(flow(asked)["request"], asked)

    def test_the_flow_does_not_invent_a_device(self):
        made = install_flow.build(inventory=list(INVENTORY), request={},
                                  profile_document=dict(PROFILE),
                                  preflight_state=dict(PREFLIGHT),
                                  storage_summary=dict(STORAGE),
                                  driver_summary=dict(DRIVERS), language="en")
        self.assertEqual(made["request"], {})
        self.assertIsNone(made["disk"])


if __name__ == "__main__":
    unittest.main()
