import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "config/hooks/live/0930-rawya-no-first-run.hook.chroot"


class FirstRunTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(HOOK.is_file(), "the first-run hook must ship with the image")
        self.text = HOOK.read_text(encoding="utf-8")

    def test_hook_is_valid_posix_shell(self):
        subprocess.run(["sh", "-n", str(HOOK)], check=True)

    def test_welcome_service_never_autoloads(self):
        self.assertIn("[Module-plasma-welcome]", self.text)
        self.assertIn("autoload=false", self.text)
        self.assertIn("/etc/xdg/kded6rc", self.text)

    def test_welcome_entry_is_not_in_the_menu(self):
        self.assertIn("rm -f /usr/share/applications/org.kde.plasma-welcome.desktop", self.text)

    def test_package_is_removed_when_possible(self):
        self.assertIn("apt-get purge", self.text)
        self.assertIn("plasma-welcome", self.text)

    def test_new_profile_starts_past_the_welcome(self):
        self.assertIn("/etc/skel/.config/plasma-welcomerc", self.text)
        self.assertIn("LastSeenVersion", self.text)

    def test_hook_refuses_a_partial_result(self):
        # If the package survived, the hook must still assert both fallbacks.
        tail = self.text.split("# Fail the build", 1)[-1]
        self.assertIn("test -f /etc/xdg/kded6rc", tail)
        self.assertIn("test ! -e /usr/share/applications/org.kde.plasma-welcome.desktop", tail)
        self.assertIn("test -s /etc/skel/.config/plasma-welcomerc", tail)


if __name__ == "__main__":
    unittest.main()
