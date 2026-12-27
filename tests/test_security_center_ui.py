"""The Security Center window must show every reason and must never act.

The window is the only thing the owner sees, so the tests check three things: the
ufw configuration is translated honestly, the window shows each section with its
own reasons, and the source contains nothing that could change the machine. The
window tests run with PyQt6 present; the source tests run everywhere.
"""
import ast
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
UI_SOURCE = LIB / "security_center_ui.py"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
    import security_center_ui as ui
    HAVE_QT = True
except Exception:
    ui = None
    HAVE_QT = False

CONF_ON = """# /etc/ufw/ufw.conf
ENABLED=yes
LOGLEVEL=low
DEFAULT_INPUT_POLICY="DROP"
DEFAULT_OUTPUT_POLICY="ACCEPT"
"""
CONF_OFF = """ENABLED=no
DEFAULT_INPUT_POLICY="ACCEPT"
"""


def security_center_headline():
    """The headline the window must show for a report with everything in order."""
    return "Security is in order: services, antivirus rules, firewall and updates all check out."


def report(state="ok", sections=None):
    """A report shaped like security_center.collect's result."""
    base = {
        "services": {"state": state, "reasons": ["2 service unit(s): 2 hardened root, 0 dedicated user."]},
        "antivirus": {"state": state, "reasons": ["antivirus rules are 3 hours old"]},
        "firewall": {"state": state, "reasons": ["the firewall is active with 2 rule(s)"]},
        "updates": {"state": state, "reasons": ["the last successful update was 20 hours ago"]},
    }
    if sections:
        base.update(sections)
    overall = "attention" if any(s["state"] == "attention" for s in base.values()) else state
    return {"state": overall, "sections": base, "attention": [], "checked_at": 0}


class UfwConfigurationTests(unittest.TestCase):
    @unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
    def test_enabled_configuration_becomes_an_active_status(self):
        self.assertEqual(ui.ufw_conf_to_status_text(CONF_ON),
                         "Status: active\nDefault: deny (incoming), allow (outgoing)")

    @unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
    def test_disabled_configuration_is_inactive(self):
        self.assertEqual(ui.ufw_conf_to_status_text(CONF_OFF), "Status: inactive")

    @unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
    def test_configuration_without_enabled_line_is_empty(self):
        self.assertEqual(ui.ufw_conf_to_status_text("LOGLEVEL=low\n"), "")

    @unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
    def test_oversized_configuration_is_refused(self):
        with self.assertRaises(ValueError):
            ui.ufw_conf_to_status_text("ENABLED=yes\n" + "x" * (17 * 1024))

    @unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
    def test_missing_file_reads_as_empty_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(ui._read_text(Path(tmp) / "gone"), "")

    @unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
    def test_default_collector_returns_all_four_sections(self):
        result = ui.default_collector(now=time.time())
        self.assertEqual(set(result["sections"]), set(ui.SECTION_ORDER))
        for name, section in result["sections"].items():
            self.assertIn(section["state"], ("ok", "attention", "unknown"))
            self.assertTrue(section["reasons"], "{} has no reason".format(name))


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed")
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def build(self, fake_report):
        calls = []

        def collector():
            calls.append(1)
            return fake_report

        dialog = ui.SecurityCenterDialog(collector=collector, language="en")
        self.addCleanup(dialog.deleteLater)
        return dialog, calls

    def test_window_shows_the_headline_and_every_section(self):
        dialog, calls = self.build(report())
        self.assertEqual(len(calls), 1, "the window must read the report once when it opens")
        self.assertIn("in order", dialog.headline.text())
        self.assertEqual(set(dialog.section_labels), set(ui.SECTION_ORDER))
        for key, label in dialog.section_labels.items():
            self.assertEqual(label.text(), dialog.copy["ok"])

    def test_attention_section_keeps_its_reason_on_screen(self):
        dialog, _ = self.build(report(sections={
            "firewall": {"state": "attention", "reasons": ["the firewall is not active"]}}))
        self.assertIn(dialog.copy["attention"], dialog.section_labels["firewall"].text())
        self.assertIn("the firewall is not active", dialog.reason_labels["firewall"].text())
        self.assertEqual(dialog.states()["firewall"], "attention")

    def test_unknown_section_is_shown_as_unknown_not_ok(self):
        dialog, _ = self.build(report(sections={
            "updates": {"state": "unknown", "reasons": ["the last update time could not be read"]}}))
        self.assertIn(dialog.copy["unknown"], dialog.section_labels["updates"].text())

    def test_every_section_prints_all_of_its_reasons(self):
        reasons = ["first reason", "second reason", "third reason"]
        dialog, _ = self.build(report(sections={
            "services": {"state": "attention", "reasons": reasons}}))
        text = dialog.reason_labels["services"].text()
        for reason in reasons:
            self.assertIn(reason, text)

    def test_check_again_reads_again_and_does_not_change_anything_else(self):
        dialog, calls = self.build(report())
        dialog.check_button.click()
        self.assertEqual(len(calls), 2)
        self.assertEqual(dialog.headline.text(), security_center_headline())

    def test_arabic_copy_is_complete(self):
        self.assertEqual(set(ui.COPY["en"]), set(ui.COPY["ar"]))
        for key in ui.SECTION_ORDER:
            self.assertIn(key, ui.COPY["ar"])

    def test_arabic_window_reads_right_to_left(self):
        from PyQt6.QtCore import Qt
        dialog = ui.SecurityCenterDialog(collector=lambda: report(), language="ar")
        self.addCleanup(dialog.deleteLater)
        self.assertEqual(dialog.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(dialog.windowTitle(), "مركز الأمان")
        self.assertEqual(dialog.headline.text(), security_center_headline())

    def test_window_has_only_check_and_close_buttons(self):
        dialog, _ = self.build(report())
        from PyQt6.QtWidgets import QPushButton
        labels = {button.text() for button in dialog.findChildren(QPushButton)}
        self.assertEqual(labels, {dialog.copy["check"], dialog.copy["close"]})


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.source = UI_SOURCE.read_text(encoding="utf-8")

    def test_source_parses(self):
        ast.parse(self.source)

    def test_window_cannot_run_a_command(self):
        for forbidden in ("subprocess", "os.system", "os.popen", "systemctl", "freshclam",
                          "sudo", "pkexec", "QProcess", "ufw enable", "ufw disable",
                          "ufw allow", "ufw reload", "ufw --force"):
            self.assertNotIn(forbidden, self.source,
                             "the security window must not contain {}".format(forbidden))

    def test_window_writes_nothing(self):
        for forbidden in ("write_text", "write_bytes", "open("):
            self.assertNotIn(forbidden, self.source,
                             "the security window must not write: {}".format(forbidden))

    def test_window_reads_the_real_sources_it_names(self):
        for needed in ("/etc/systemd/system", "/var/lib/clamav", "/etc/ufw/ufw.conf"):
            self.assertIn(needed, self.source)

    def test_window_has_no_hidden_action_button(self):
        self.assertNotIn("QCheckBox", self.source)
        self.assertNotIn("QLineEdit", self.source)


if __name__ == "__main__":
    unittest.main()
