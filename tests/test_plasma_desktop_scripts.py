"""Run the packaged desktop-default JavaScript against scripted Plasma replies.

This is a Qt JavaScript-engine fixture, not a live Plasma session test.
"""
import json
import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"


class DesktopDefaultsScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtQml import QJSEngine
            from PyQt6.QtWidgets import QApplication
        except ModuleNotFoundError as exc:
            raise unittest.SkipTest("Qt JavaScript engine is not installed here") from exc
        cls.app = QApplication.instance() or QApplication([])
        cls.engine_class = QJSEngine

    def run_script(self, component, setup):
        entry = (LIB / f"desktop_{component}.sh").read_text(encoding="utf-8")
        script = entry.split(f"apply_plasma_default {component} '\n", 1)[1].rsplit("'", 1)[0]
        engine = self.engine_class()
        result = engine.evaluate("var messages = []; function print(value) { messages.push(value); }\n" + setup)
        self.assertFalse(result.isError(), result.toString())
        result = engine.evaluate(script, f"desktop_{component}.sh")
        error = result.toString() if result.isError() else ""
        observed = engine.evaluate("JSON.stringify({messages, observed})")
        self.assertFalse(observed.isError(), observed.toString())
        return error, json.loads(observed.toString())

    def test_wallpaper_only_acknowledges_if_every_desktop_reports_it(self):
        fixture = '''
            var observed = [];
            function buildDesktop(reject) {
                const configs = {};
                return {
                    wallpaperPlugin: "original",
                    writeConfig(key, value) { if (!reject) configs[key] = value; },
                    readConfig(key, defaultValue) { return configs[key] || defaultValue; },
                };
            }
            const first = buildDesktop(false), second = buildDesktop(%s);
            function desktops() { return [first, second]; }
        '''
        for reject in ("false", "true"):
            with self.subTest(reject=reject):
                error, state = self.run_script("wallpaper", fixture % reject)
                if reject == "true":
                    self.assertIn("did not stick", error)
                    self.assertEqual(state["messages"], [])
                else:
                    self.assertFalse(error)
                    self.assertEqual(state["messages"], ["RAWYA_APPLIED"])

    def test_no_panels_reports_that_plasma_is_not_ready(self):
        for component in ("panel", "launcher"):
            with self.subTest(component=component):
                error, state = self.run_script(component, "var observed = {}; function panels() { return []; }")
                self.assertFalse(error)
                self.assertEqual(state["messages"], ["RAWYA_WAIT"])

    def test_panel_rolls_back_on_failed_readback(self):
        error, state = self.run_script("panel", '''
            var observed = {location: "bottom", height: 40};
            Object.defineProperty(observed, "hiding", {get: () => "none", set: () => {}, enumerable: true});
            function panels() { return [observed]; }
        ''')
        self.assertIn("did not stick", error)
        self.assertEqual(state["observed"], {"location": "bottom", "height": 40, "hiding": "none"})
        self.assertEqual(state["messages"], [])

    def test_launcher_rolls_back_both_settings_on_failed_readback(self):
        error, state = self.run_script("launcher", '''
            var observed = {icon: "saved-icon", menuLabel: "Saved"};
            const launcher = {
                readConfig(key, fallback) { return observed[key] || fallback; },
                writeConfig(key, value) { if (value !== "Abo Rawya") observed[key] = value; },
                reloadConfig() {},
            };
            function panels() {
                return [{location: "bottom", widgetIds: [5], widgets: () => [launcher]}];
            }
        ''')
        self.assertIn("did not stick", error)
        self.assertEqual(state["observed"], {"icon": "saved-icon", "menuLabel": "Saved"})
        self.assertEqual(state["messages"], [])
