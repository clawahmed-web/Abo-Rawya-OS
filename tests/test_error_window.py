"""The error window draws the panel data and starts nothing by itself."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
except ModuleNotFoundError as exc:  # the source-only review jobs have no Qt
    raise unittest.SkipTest("PyQt6 is not installed here") from exc

import error_panel  # noqa: E402
import error_window  # noqa: E402
import localization  # noqa: E402

app = QApplication.instance() or QApplication([])


def dll(**kwargs):
    base = {"text": "vcruntime140.dll was not found", "path": "C:/Games/x/game.exe"}
    base.update(kwargs)
    return base


class Clipboard:
    def __init__(self):
        self.text = ""

    def setText(self, value):
        self.text = value


class Launcher:
    def __init__(self):
        self.opened = []

    def __call__(self, path):
        self.opened.append(path)
        return True


class DrawTests(unittest.TestCase):
    def setUp(self):
        self.config = tempfile.TemporaryDirectory()
        self.addCleanup(self.config.cleanup)
        self.previous_config = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = self.config.name
        self.addCleanup(self._restore_config)
        localization.save_language("ar")
        self.clipboard = Clipboard()
        self.launcher = Launcher()
        self.window = error_window.ErrorWindow(dll(), launcher=self.launcher, clipboard=self.clipboard)
        self.addCleanup(self.window.close)

    def test_the_window_title_is_the_panel_title(self):
        self.assertEqual(self.window.windowTitle(), error_panel.panel(dll())["title"])

    def test_the_size_follows_the_panel(self):
        data = error_panel.panel(dll())
        self.assertEqual(self.window.width(), data["width"])
        self.assertEqual(self.window.minimumHeight(), data["height"])

    def test_every_block_is_drawn(self):
        data = error_panel.panel(dll())
        self.assertEqual(len(self.window.block_labels), len(data["blocks"]))
        for (heading, body), block in zip(self.window.block_labels, data["blocks"]):
            self.assertEqual(heading.text(), block["heading"])
            self.assertEqual(body.text(), block["body"])

    def test_every_button_is_drawn_in_order(self):
        data = error_panel.panel(dll())
        drawn = [button["id"] for button in data["buttons"]]
        self.assertEqual(list(self.window.buttons), drawn)
        for button in data["buttons"]:
            self.assertEqual(self.window.buttons[button["id"]].text(), button["label"])

    def _restore_config(self):
        if self.previous_config is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self.previous_config

    def test_the_window_is_right_to_left_in_arabic(self):
        self.assertEqual(self.window.layoutDirection(), Qt.LayoutDirection.RightToLeft)

    def test_the_window_is_left_to_right_in_english(self):
        localization.save_language("en")
        window = error_window.ErrorWindow(dll(), clipboard=self.clipboard)
        self.addCleanup(window.close)
        self.assertEqual(window.layoutDirection(), Qt.LayoutDirection.LeftToRight)

    def test_nothing_outside_the_data_is_shown(self):
        data = error_panel.panel(dll())
        shown = self.window.labels()
        self.assertIn(data["title"], shown)
        self.assertIn(data["headline"], shown)
        for block in data["blocks"]:
            self.assertIn(block["heading"], shown)
            self.assertIn(block["body"], shown)

    def test_copying_copies_the_panel_text(self):
        self.assertTrue(self.window.press({"id": error_panel.COPY}))
        self.assertEqual(self.clipboard.text, error_panel.panel(dll())["copy_text"])

    def test_opening_the_folder_goes_through_the_launcher(self):
        button = next(b for b in error_panel.panel(dll())["buttons"] if b["id"] == error_panel.OPEN_FOLDER)
        self.assertTrue(self.window.press(button))
        self.assertEqual(len(self.launcher.opened), 1)
        self.assertTrue(self.launcher.opened[0])

    def test_opening_a_folder_without_a_launcher_starts_nothing(self):
        window = error_window.ErrorWindow(dll(), clipboard=self.clipboard)
        self.addCleanup(window.close)
        button = next(b for b in window.data["buttons"] if b["id"] == error_panel.OPEN_FOLDER)
        self.assertFalse(window.press(button))
        self.assertTrue(window.message_label.text())

    def test_close_closes_the_window(self):
        self.window.show()
        self.assertTrue(self.window.press({"id": error_panel.CLOSE}))
        self.assertFalse(self.window.isVisible())

    def test_a_button_the_panel_did_not_ask_for_is_refused(self):
        with self.assertRaises(ValueError):
            self.window.press({"id": "install_everything"})

    def test_something_that_is_not_a_button_is_refused(self):
        with self.assertRaises(ValueError):
            self.window.press("copy")

    def test_an_unknown_error_still_draws_with_its_own_headline(self):
        window = error_window.ErrorWindow({"text": "something odd"}, clipboard=self.clipboard)
        self.addCleanup(window.close)
        self.assertEqual(window.headline_label.text(), error_panel.panel({"text": "something odd"})["headline"])
        self.assertTrue(window.data["unknown"])

    def test_the_window_needs_a_report(self):
        with self.assertRaises(ValueError):
            error_window.ErrorWindow("vcruntime140.dll was not found")


if __name__ == "__main__":
    unittest.main()
