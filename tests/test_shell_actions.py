import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from shell_actions import activate, entries_for, find

APPS = {"Files": ("dolphin", ()), "System Settings": ("systemsettings", ())}
PAGES = [("page:settings", "الإعدادات", ("settings",)), ("page:health", "صحة النظام")]
COMMANDS = [("cmd:disk-format", "تنسيق القرص", ("format",), True),
            ("cmd:refresh", "تحديث القائمة", ("refresh",), False)]
ENTRIES = entries_for(APPS, PAGES, COMMANDS)


class Entries(unittest.TestCase):
    def test_apps_pages_and_commands_are_all_there(self):
        ids = [e.id for e in ENTRIES]
        self.assertIn("app:files", ids)
        self.assertIn("page:settings", ids)
        self.assertIn("cmd:refresh", ids)

    def test_a_dangerous_command_is_marked(self):
        self.assertTrue(find(ENTRIES, "cmd:disk-format").dangerous)

    def test_find_returns_none_for_a_stranger(self):
        self.assertIsNone(find(ENTRIES, "nope"))


class Activate(unittest.TestCase):
    def test_a_safe_choice_runs(self):
        called = []
        verdict, result = activate(ENTRIES, "cmd:refresh", executor=lambda e: called.append(e.id))
        self.assertEqual(verdict, "run")
        self.assertEqual(called, ["cmd:refresh"])

    def test_a_dangerous_choice_asks_and_runs_nothing(self):
        called = []
        verdict, result = activate(ENTRIES, "cmd:disk-format", executor=lambda e: called.append(e.id))
        self.assertEqual(verdict, "ask")
        self.assertIsNone(result)
        self.assertEqual(called, [])

    def test_a_confirmed_choice_runs(self):
        called = []
        verdict, result = activate(ENTRIES, "cmd:disk-format", confirmed=True,
                                   executor=lambda e: called.append(e.id) or "done")
        self.assertEqual(verdict, "run")
        self.assertEqual(result, "done")
        self.assertEqual(called, ["cmd:disk-format"])

    def test_an_unknown_choice_runs_nothing(self):
        called = []
        verdict, _ = activate(ENTRIES, "nope", executor=lambda e: called.append(e.id))
        self.assertEqual(verdict, "missing")
        self.assertEqual(called, [])

    def test_confirmed_is_strict(self):
        called = []
        activate(ENTRIES, "cmd:disk-format", confirmed="yes", executor=lambda e: called.append(e.id))
        self.assertEqual(called, [])
