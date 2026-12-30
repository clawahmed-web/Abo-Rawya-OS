"""The error window as data: a title, the blocks, the buttons and a size that fits."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import error_guide as guide
import error_panel as panel


def dll(**kwargs):
    base = {"text": "vcruntime140.dll was not found", "path": "C:/Games/x/game.exe"}
    base.update(kwargs)
    return base


class TitleTests(unittest.TestCase):
    def test_the_title_names_the_error(self):
        self.assertEqual(panel.panel(dll())["title"], "خطأ: ملف DLL ناقص")

    def test_the_headline_is_the_guide_line(self):
        self.assertEqual(panel.panel(dll())["headline"],
                         guide.explain(dll())["what"])

    def test_the_panel_keeps_the_guide_id(self):
        self.assertEqual(panel.panel(dll())["id"], "missing_dll")

    def test_a_known_error_is_not_unknown(self):
        self.assertFalse(panel.panel(dll())["unknown"])

    def test_an_unknown_error_is_marked_unknown(self):
        self.assertTrue(panel.panel({"text": "something odd"})["unknown"])

    def test_an_unknown_error_still_gets_an_honest_headline(self):
        self.assertEqual(panel.panel({"text": "something odd"})["headline"], guide.NO_IDEA)


class BlockTests(unittest.TestCase):
    def test_the_cause_is_the_first_block(self):
        self.assertEqual(panel.panel(dll())["blocks"][0]["heading"], "السبب")

    def test_the_steps_are_the_second_block(self):
        self.assertEqual(panel.panel(dll())["blocks"][1]["heading"], "الحل")

    def test_the_source_block_appears_when_the_guide_has_one(self):
        headings = [block["heading"] for block in panel.panel(dll())["blocks"]]
        self.assertIn("المصدر الرسمي", headings)

    def test_an_error_without_a_source_has_no_source_block(self):
        headings = [block["heading"] for block in panel.panel({"code": 13})["blocks"]]
        self.assertNotIn("المصدر الرسمي", headings)

    def test_the_steps_are_numbered_from_one(self):
        steps = panel.panel(dll())["steps"]
        self.assertEqual(steps[0]["number"], 1)

    def test_every_step_carries_its_text(self):
        for step in panel.panel(dll())["steps"]:
            self.assertTrue(step["text"])

    def test_the_step_count_matches_the_guide(self):
        self.assertEqual(len(panel.panel(dll())["steps"]), len(guide.explain(dll())["steps"]))

    def test_the_blocks_carry_no_empty_body(self):
        for block in panel.panel(dll())["blocks"]:
            self.assertTrue(block["body"])

    def test_an_unknown_error_has_blocks_too(self):
        self.assertTrue(panel.panel({"text": "something odd"})["blocks"])


class ButtonTests(unittest.TestCase):
    def ids(self, report):
        return [button["id"] for button in panel.panel(report)["buttons"]]

    def test_copy_and_close_are_always_there(self):
        self.assertEqual(self.ids({"text": "something odd"}), [panel.COPY, panel.CLOSE])

    def test_a_path_earns_the_open_button(self):
        self.assertIn(panel.OPEN_FOLDER, self.ids(dll()))

    def test_no_path_means_no_open_button(self):
        self.assertNotIn(panel.OPEN_FOLDER, self.ids({"code": 13}))

    def test_the_open_button_carries_the_folder(self):
        button = [item for item in panel.panel(dll())["buttons"]
                  if item["id"] == panel.OPEN_FOLDER][0]
        self.assertEqual(button["path"], "C:/Games/x")

    def test_a_windows_path_is_read_with_backslashes(self):
        report = dll(path="D:\\Games\\y\\game.exe")
        button = [item for item in panel.panel(report)["buttons"]
                  if item["id"] == panel.OPEN_FOLDER][0]
        self.assertEqual(button["path"], "D:/Games/y")

    def test_a_path_with_no_folder_earns_no_button(self):
        self.assertNotIn(panel.OPEN_FOLDER, self.ids(dll(path="game.exe")))

    def test_every_button_has_a_label(self):
        for button in panel.panel(dll())["buttons"]:
            self.assertTrue(button["label"])

    def test_close_is_last(self):
        self.assertEqual(self.ids(dll())[-1], panel.CLOSE)

    def test_no_button_promises_a_repair(self):
        for button in panel.panel(dll())["buttons"]:
            self.assertNotIn("صلّح", button["label"])
            self.assertNotIn("حمّل", button["label"])


class SizeTests(unittest.TestCase):
    def test_the_width_is_the_panel_width(self):
        self.assertEqual(panel.panel(dll())["width"], panel.PANEL_WIDTH)

    def test_a_short_answer_keeps_the_floor(self):
        self.assertGreaterEqual(panel.panel({"code": 2})["height"], panel.MIN_HEIGHT)

    def test_a_long_answer_stops_at_the_ceiling(self):
        report = {"text": "threat removed " + "x" * 4000, "path": "C:/a/b.dll"}
        self.assertLessEqual(panel.panel(report)["height"], panel.MAX_HEIGHT)

    def test_the_height_grows_with_the_steps(self):
        short = panel.panel({"code": 2})["height"]
        long = panel.panel(dll())["height"]
        self.assertGreaterEqual(long, short)


class CopyTests(unittest.TestCase):
    def test_the_copied_text_is_the_guide_paragraph(self):
        self.assertEqual(panel.panel(dll())["copy_text"], guide.explain(dll())["text"])

    def test_the_copied_text_starts_with_the_honest_line_when_unknown(self):
        text = panel.panel({"text": "something odd"})["copy_text"]
        self.assertTrue(text.startswith(guide.NO_IDEA))

    def test_the_summary_carries_the_headline(self):
        self.assertIn("dll", panel.summary(panel.panel(dll())).lower())

    def test_the_summary_carries_the_first_step(self):
        self.assertIn("الخطوة الأولى", panel.summary(panel.panel(dll())))

    def test_a_summary_that_is_not_a_panel_is_refused(self):
        with self.assertRaises(ValueError):
            panel.summary("خطأ")

    def test_a_panel_without_a_headline_is_refused(self):
        with self.assertRaises(ValueError):
            panel.summary({"title": "x"})


class ValidationTests(unittest.TestCase):
    def test_a_report_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            panel.panel("permission denied")

    def test_a_bad_report_from_the_guide_still_raises(self):
        with self.assertRaises(ValueError):
            panel.panel({"text": 5})

    def test_the_module_carries_no_network_code(self):
        source = (LIB / "error_panel.py").read_text(encoding="utf-8")
        for word in ("import socket", "import urllib", "import requests", "urlopen"):
            self.assertNotIn(word, source)

    def test_the_module_opens_no_window_itself(self):
        source = (LIB / "error_panel.py").read_text(encoding="utf-8")
        self.assertNotIn("PyQt6", source)


if __name__ == "__main__":
    unittest.main()
