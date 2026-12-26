"""Regression coverage for the desktop behaviour acceptance testing confirmed.

Themes, Dock favorites, the Theme Editor and the file-manager association all
passed owner acceptance testing once. These tests pin that behaviour to the
exact build, so a later change cannot quietly take it away.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import favorites
import file_manager
import hub
import preferences
import theme_editor
import theme_store
from themes import PRESETS, AURORA, LAYOUTS, DOCKS

app = QApplication.instance() or QApplication(sys.argv)


class Isolated(unittest.TestCase):
    """Keep every test away from the real preferences and theme folder."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._old = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self._tmp.name
        self.addCleanup(self._restore)

    def _restore(self):
        if self._old is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._old


class ThemeSwitchTests(Isolated):
    def test_every_shipped_theme_applies_and_persists(self):
        window = hub.Hub()
        self.addCleanup(window.close)
        for theme_id, theme in PRESETS.items():
            window.theme_choice.setCurrentIndex(window.theme_choice.findData(theme_id))
            app.processEvents()
            self.assertEqual(window.theme.id, theme_id)
            self.assertIn(theme.background, window.styleSheet())
            self.assertEqual(preferences.load()["theme"], theme_id)
            self.assertEqual(len(window.buttons), len(hub.APPS))

    def test_layout_and_dock_follow_the_theme(self):
        window = hub.Hub()
        self.addCleanup(window.close)
        seen = set()
        for theme_id, theme in PRESETS.items():
            window.apply_theme(theme)
            app.processEvents()
            self.assertIn(theme.layout, LAYOUTS)
            self.assertIn(theme.dock, DOCKS)
            dock = {"left": window.dock_left, "right": window.dock_right, "bottom": window.dock_bottom}[theme.dock]
            self.assertGreaterEqual(dock.count(), len(favorites.DEFAULT_FAVORITES))
            seen.add((window.grid.indexOf(window.buttons["Files"]), theme.dock))
        self.assertEqual(len({dock for _, dock in seen}), len({theme.dock for theme in PRESETS.values()}))

    def test_undo_returns_to_the_previous_theme(self):
        window = hub.Hub()
        self.addCleanup(window.close)
        first = window.theme.id
        other = next(t for t in PRESETS if t != first)
        window.theme_choice.setCurrentIndex(window.theme_choice.findData(other))
        app.processEvents()
        self.assertEqual(window.theme.id, other)
        window.undo_theme()
        app.processEvents()
        self.assertEqual(window.theme.id, first)


class DockFavoriteTests(Isolated):
    def test_add_and_remove_persist_across_a_restart(self):
        window = hub.Hub()
        self.addCleanup(window.close)
        window.set_favorites(["Browser", "Mascot Studio"])
        self.assertEqual(sorted(window.dock_buttons), ["Browser", "Mascot Studio"])
        self.assertEqual(preferences.load()["favorites"], ["Browser", "Mascot Studio"])
        again = hub.Hub()
        self.addCleanup(again.close)
        self.assertEqual(sorted(again.dock_buttons), ["Browser", "Mascot Studio"])

    def test_unknown_and_repeated_entries_are_dropped(self):
        window = hub.Hub()
        self.addCleanup(window.close)
        window.set_favorites(["Files", "Files", "Not An App", 42, ""])
        self.assertEqual(sorted(window.dock_buttons), ["Files"])
        self.assertEqual(preferences.load()["favorites"], ["Files"])

    def test_the_dock_never_grows_past_six(self):
        window = hub.Hub()
        self.addCleanup(window.close)
        window.set_favorites(list(hub.APPS))
        self.assertEqual(len(window.dock_buttons), 6)


class ThemeEditorTests(Isolated):
    def test_save_installs_the_edited_theme_and_reset_starts_from_the_base(self):
        saved = []
        editor = theme_editor.ThemeEditor(installer=lambda theme: saved.append(theme) or theme.id)
        self.addCleanup(editor.close)
        editor.fields["accent"].setText("#123456")
        app.processEvents()
        self.assertTrue(editor.save_theme())
        self.assertEqual(saved[0].accent, "#123456")
        self.assertEqual(saved[0].id, "my-theme")
        fresh = theme_editor.ThemeEditor()
        self.addCleanup(fresh.close)
        self.assertEqual(fresh.fields["accent"].text(), AURORA.accent)
        self.assertEqual(fresh.layout_choice.currentText(), AURORA.layout)
        self.assertEqual(fresh.dock.currentText(), AURORA.dock)

    def test_an_invalid_colour_blocks_saving(self):
        editor = theme_editor.ThemeEditor(installer=lambda theme: self.fail("must not save"))
        self.addCleanup(editor.close)
        editor.fields["accent"].setText("not-a-colour")
        app.processEvents()
        self.assertFalse(editor.save_button.isEnabled())
        self.assertFalse(editor.save_theme())

    def test_swatch_follows_the_typed_colour(self):
        editor = theme_editor.ThemeEditor()
        self.addCleanup(editor.close)
        editor.fields["surface"].setText("#0f0f0f")
        app.processEvents()
        self.assertIn("#0f0f0f", editor.swatches["surface"].styleSheet())
        self.assertIn("#8f9bd6", editor.swatches["surface"].styleSheet())

    def test_a_saved_theme_survives_into_the_theme_list(self):
        editor = theme_editor.ThemeEditor()
        self.addCleanup(editor.close)
        editor.fields["id"].setText("regression-theme")
        editor.fields["name"].setText("Regression")
        self.assertTrue(editor.save_theme())
        self.assertIn("regression-theme", theme_store.all_themes())


class FileManagerTests(unittest.TestCase):
    def test_launch_plans_for_both_approved_managers(self):
        self.assertEqual(tuple(file_manager.launch_plan("dolphin", "/tmp")), ("dolphin", ("/tmp",)))
        self.assertEqual(tuple(file_manager.launch_plan("nemo", "/tmp")),
                         ("nemo", ("--no-desktop", "/tmp")))
        self.assertEqual(tuple(file_manager.launch_plan("dolphin")), ("dolphin", ()))

    def test_only_dolphin_and_nemo_are_accepted(self):
        for bad in ("thunar", "nautilus", "", None, "Dolphin"):
            with self.assertRaises(ValueError):
                file_manager.launch_plan(bad)

    def test_default_manager_is_written_and_confirmed(self):
        calls = []

        class Result:
            def __init__(self, out):
                self.returncode = 0
                self.stdout = out
                self.stderr = ""

        def runner(args, **kwargs):
            calls.append(args)
            return Result("nemo.desktop" if args[1] == "query" else "")

        applications = Path(tempfile.mkdtemp())
        (applications / "nemo.desktop").write_text("[Desktop Entry]\n")
        chosen = file_manager.set_default(
            "nemo", finder=lambda name: "/usr/bin/" + name, runner=runner,
            applications=applications)
        self.assertEqual(chosen, "nemo")
        self.assertEqual(calls[0], ["/usr/bin/xdg-mime", "default", "nemo.desktop", "inode/directory"])
        self.assertEqual(calls[1], ["/usr/bin/xdg-mime", "query", "default", "inode/directory"])

    def test_a_manager_that_does_not_confirm_is_rejected(self):
        class Result:
            def __init__(self, out):
                self.returncode = 0
                self.stdout = out
                self.stderr = ""

        applications = Path(tempfile.mkdtemp())
        (applications / "nemo.desktop").write_text("[Desktop Entry]\n")
        with self.assertRaises(ValueError):
            file_manager.set_default(
                "nemo", finder=lambda name: "/usr/bin/" + name,
                runner=lambda args, **kwargs: Result("dolphin.desktop"),
                applications=applications)

    def test_a_missing_manager_is_not_selected(self):
        applications = Path(tempfile.mkdtemp())
        with self.assertRaises(ValueError):
            file_manager.set_default("nemo", finder=lambda name: None,
                                     runner=lambda *a, **k: None, applications=applications)


class ExactBuildTests(unittest.TestCase):
    def test_the_shipped_theme_set_is_pinned(self):
        self.assertEqual(set(PRESETS), {"aurora", "paper", "arcade"})

    def test_the_shipped_app_set_is_pinned(self):
        expected = {"Files", "Browser", "System Settings", "Top Bubble", "Abshdy Mascot",
                    "Mascot Studio", "Mascot Playground", "Document Reader", "Reversible Trash"}
        self.assertTrue(expected.issubset(set(hub.APPS)))
        for label, (program, arguments) in hub.APPS.items():
            self.assertIsInstance(label, str)
            self.assertTrue(program)
            self.assertIsInstance(arguments, tuple)

    def test_the_default_favorites_are_pinned(self):
        self.assertEqual(tuple(favorites.DEFAULT_FAVORITES), ("Files", "Browser", "System Settings"))


if __name__ == "__main__":
    unittest.main()
