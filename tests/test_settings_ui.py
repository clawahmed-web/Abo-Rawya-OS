import ast,unittest
from pathlib import Path
class SettingsTests(unittest.TestCase):
    def test_controls(self):
        root=Path(__file__).resolve().parents[1]/"config/includes.chroot"
        s=(root/"usr/lib/abo-rawya/settings.py").read_text();ast.parse(s)
        for k in ("setRange(48,180)","setRange(.2,2)","save(p)","fill(DEFAULTS)"):self.assertIn(k,s)
        self.assertIn("settings.py",(root/"usr/share/applications/abo-rawya-settings.desktop").read_text())
    def test_storage_preflight_is_exposed_as_read_only_settings_dialog(self):
        root=Path(__file__).resolve().parents[1]/"config/includes.chroot"
        settings=(root/"usr/lib/abo-rawya/settings.py").read_text()
        ui=(root/"usr/lib/abo-rawya/storage_preflight_ui.py").read_text()
        ast.parse(settings);ast.parse(ui)
        self.assertIn("StoragePreflightDialog",settings)
        self.assertIn("open_storage_preflight",settings)
        tree=ast.parse(settings)
        cls=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name=="Settings")
        self.assertIn("open_storage_preflight",{node.name for node in cls.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))})
        self.assertIn("No disk is selected",ui)
        self.assertIn("Rescan devices",ui)
        self.assertIn("SingleSelection",ui)
        self.assertIn("PREVIEW ONLY",ui)
        self.assertIn("not saved",ui)
        self.assertNotIn("selected_install_target",ui)
        self.assertNotIn("subprocess.run",ui)
        self.assertNotIn("parted",ui)
        self.assertNotIn("mkfs",ui)
