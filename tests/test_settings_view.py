"""The settings the shell really has: read from their owners, written through them."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import glass_budget  # noqa: E402
import preferences  # noqa: E402
import repaint_gate  # noqa: E402
import settings_view  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = Path(self.folder) / "preferences.json"

    def test_the_values_are_the_stored_ones(self):
        preferences.save({"theme": "arcade", "glass_quality": "performance", "max_fps": 30}, self.path)
        values = settings_view.current(self.path)
        self.assertEqual(values["theme"], "arcade")
        self.assertEqual(values["glass_quality"], "performance")
        self.assertEqual(values["max_fps"], 30)

    def test_a_save_writes_and_answers_only_what_changed(self):
        changed = settings_view.save({"glass_quality": "quality"}, self.path)
        self.assertEqual(changed, {"glass_quality": "quality"})
        self.assertEqual(preferences.load(self.path)["glass_quality"], "quality")

    def test_saving_the_same_value_again_changes_nothing(self):
        settings_view.save({"max_fps": 30}, self.path)
        self.assertEqual(settings_view.save({"max_fps": 30}, self.path), {})

    def test_every_value_is_checked_by_the_module_that_owns_it(self):
        for bad in ({"theme": "no-such-theme"},
                    {"glass_quality": "ultra"},
                    {"max_fps": repaint_gate.MAX_FPS + 1},
                    {"language": "klingon"},
                    {"storage_dir": "/definitely/not/here"}):
            with self.assertRaises(ValueError):
                settings_view.save(bad, self.path)

    def test_a_setting_nobody_wrote_is_refused(self):
        with self.assertRaises(ValueError):
            settings_view.save({"colour": "red"}, self.path)

    def test_the_storage_folder_falls_back_to_a_real_default(self):
        self.assertTrue(settings_view.storage_folder("").endswith("abo-rawya"))
        chosen = tempfile.mkdtemp()
        self.assertEqual(settings_view.storage_folder(chosen), chosen)
        self.assertEqual(settings_view.save({"storage_dir": chosen}, self.path),
                         {"storage_dir": chosen})

    def test_the_screen_names_every_setting_in_the_language_asked_for(self):
        english = settings_view.screen("en")
        arabic = settings_view.screen("ar")
        self.assertEqual([field["id"] for field in english["fields"]],
                         ["language", "theme", "glass_quality", "max_fps", "storage_dir"])
        self.assertEqual([field["label"] for field in arabic["fields"]],
                         ["اللغة", "المظهر", "جودة الزجاج", "معدل الرسم", "مكان التخزين"])
        self.assertEqual(english["title"], "Settings")
        self.assertEqual(arabic["title"], "الإعدادات")

    def test_the_choices_are_the_ones_the_owners_offer(self):
        screen = settings_view.screen("en")
        by_id = {field["id"]: field for field in screen["fields"]}
        self.assertEqual([value for value, _ in by_id["theme"]["options"]],
                         list(__import__("themes").PRESETS))
        self.assertEqual([value for value, _ in by_id["glass_quality"]["options"]],
                         list(glass_budget.QUALITIES))
        self.assertEqual(by_id["max_fps"]["minimum"], repaint_gate.MIN_FPS)
        self.assertEqual(by_id["max_fps"]["maximum"], repaint_gate.MAX_FPS)


if __name__ == "__main__":
    unittest.main()
