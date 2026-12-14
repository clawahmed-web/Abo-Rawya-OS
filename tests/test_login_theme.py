from pathlib import Path
import configparser
import unittest
ROOT = Path(__file__).resolve().parents[1] / "config/includes.chroot"
class LoginTheme(unittest.TestCase):
    def test_theme_selection(self):
        cfg = configparser.ConfigParser()
        cfg.read(ROOT / "etc/sddm.conf.d/60-abo-rawya-theme.conf")
        name = cfg["Theme"]["Current"]
        theme = ROOT / "usr/share/sddm/themes" / name
        self.assertTrue((theme / "Main.qml").is_file())
        self.assertTrue((theme / "metadata.desktop").is_file())
    def test_login_delegation(self):
        qml = (ROOT / "usr/share/sddm/themes/abo-rawya/Main.qml").read_text()
        self.assertIn("TextInput.Password", qml)
        self.assertIn("sddm.login(username.text, password.text, sessions.currentIndex)", qml)
        self.assertIn("onLoginFailed", qml)
        self.assertNotIn("XMLHttpRequest", qml)
if __name__ == "__main__":
    unittest.main()
