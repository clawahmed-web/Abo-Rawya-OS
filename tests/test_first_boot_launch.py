"""The login-time start asks once, and stays out of the way after that."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "config", "includes.chroot", "usr", "lib", "abo-rawya"))

import first_boot  # noqa: E402
import first_boot_gate  # noqa: E402
import first_boot_launch  # noqa: E402

DESKTOP = os.path.join(HERE, "config", "includes.chroot", "etc", "xdg", "autostart",
                       "abo-rawya-first-boot.desktop")

try:
    from PyQt6.QtWidgets import QApplication  # noqa: F401
    HAVE_QT = True
except ModuleNotFoundError:
    HAVE_QT = False


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class ALoginAsksOnlyOnce(unittest.TestCase):
    def test_a_machine_that_was_never_set_up_is_asked(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "first-boot.json")
            decision = first_boot_launch.plan(path, config_home=folder)
            self.assertTrue(decision["ask"])
            self.assertFalse(decision["decision"])
            self.assertEqual(decision["line"], first_boot_launch.ASK)

    def test_a_machine_that_was_set_up_is_not_asked_again(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "first-boot.json")
            setup = first_boot.Setup()
            for step, value in (("language", "ar"), ("region", "Africa/Cairo"),
                                ("keyboard", "ar"), ("network", "wifi"),
                                ("account", {"set": True}),
                                ("privacy", {"telemetry": False, "crash_reports": False}),
                                ("engine", {"choice": "cloudflare"})):
                setup.answer(step, value)
            result = first_boot_gate.finish(setup, path)
            self.assertTrue(result["complete"])
            decision = first_boot_launch.plan(path, config_home=folder)
            self.assertFalse(decision["ask"])
            self.assertFalse(decision["decision"])
            self.assertEqual(decision["line"], first_boot_launch.QUIET)

    def test_a_login_that_owes_nothing_opens_no_window(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "first-boot.json")
            setup = first_boot.Setup()
            for step, value in (("language", "ar"), ("region", "Africa/Cairo"),
                                ("keyboard", "ar"), ("network", "wifi"),
                                ("account", {"set": True}),
                                ("privacy", {"telemetry": False, "crash_reports": False}),
                                ("engine", {"choice": "cloudflare"})):
                setup.answer(step, value)
            first_boot_gate.finish(setup, path)
            self.assertEqual(first_boot_launch.main([], path, config_home=folder), 0)

    def test_the_autostart_entry_runs_the_launcher_and_is_hidden(self):
        with open(DESKTOP, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("Exec=", text)
        self.assertIn("/usr/lib/abo-rawya/first_boot_launch.py", text)
        self.assertIn("NoDisplay=true", text)
        self.assertIn("Terminal=false", text)
        self.assertIn("Name[ar]=", text)


if __name__ == "__main__":
    unittest.main()
