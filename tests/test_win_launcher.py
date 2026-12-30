"""A desktop entry is a strict little file; it gets written only when it is valid."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import win_launcher

ARGV = ["xfreerdp", "/v:192.168.122.41", "/app:program:C:\\Tools\\calc.exe"]


def launcher(**changes):
    item = {"label": "Calculator", "argv": list(ARGV)}
    item.update(changes)
    return item


class LabelTests(unittest.TestCase):
    def test_a_missing_label_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(label=None))["reason"], win_launcher.NO_LABEL)

    def test_a_blank_label_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(label="  "))["reason"], win_launcher.NO_LABEL)

    def test_a_long_label_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(label="x" * 61))["reason"], win_launcher.LONG_LABEL)

    def test_a_label_with_a_newline_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(label="Calc\nIcon=/bin/sh"))["reason"],
                         win_launcher.BAD_LABEL)

    def test_a_label_starting_with_equals_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(label="=calc"))["reason"], win_launcher.BAD_LABEL)

    def test_a_label_is_trimmed(self):
        self.assertEqual(win_launcher.entry(launcher(label="  Calculator "))["label"], "Calculator")

    def test_the_file_name_comes_from_the_label(self):
        self.assertEqual(win_launcher.entry(launcher(label="My Calc!"))["file"], "my-calc.desktop")

    def test_a_label_with_no_usable_characters_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(label="???"))["reason"], win_launcher.EMPTY_NAME)

    def test_a_launcher_must_be_a_mapping(self):
        with self.assertRaises(ValueError):
            win_launcher.entry(["Calculator"])


class ArgvTests(unittest.TestCase):
    def test_a_missing_argv_is_refused(self):
        item = launcher()
        del item["argv"]
        self.assertEqual(win_launcher.entry(item)["reason"], win_launcher.NO_ARGV)

    def test_an_empty_argv_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(argv=[]))["reason"], win_launcher.BAD_ARGV)

    def test_a_string_argv_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(argv="xfreerdp"))["reason"], win_launcher.BAD_ARGV)

    def test_a_non_string_argument_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(argv=["xfreerdp", 5]))["reason"], win_launcher.BAD_ARGV)

    def test_an_absolute_program_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(argv=["/usr/bin/xfreerdp"]))["reason"],
                         win_launcher.BAD_PROGRAM)

    def test_a_newline_in_an_argument_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(argv=["xfreerdp", "/v:1.2.3.4\nExec=/bin/sh"]))["reason"],
                         win_launcher.BAD_ARGUMENT)

    def test_the_argv_is_copied_not_shared(self):
        source = list(ARGV)
        result = win_launcher.entry(launcher(argv=source))
        source.append("extra")
        self.assertEqual(result["argv"], ARGV)


class IconTests(unittest.TestCase):
    def test_no_icon_is_allowed(self):
        self.assertEqual(win_launcher.entry(launcher())["icon"], "")

    def test_a_theme_name_is_allowed(self):
        self.assertEqual(win_launcher.entry(launcher(icon="utilities-terminal"))["icon"], "utilities-terminal")

    def test_an_absolute_path_is_allowed(self):
        self.assertEqual(win_launcher.entry(launcher(icon="/usr/share/icons/x.png"))["icon"],
                         "/usr/share/icons/x.png")

    def test_a_relative_path_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(icon="icons/x.png"))["reason"], win_launcher.BAD_ICON)

    def test_traversal_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(icon="/usr/../../etc/passwd"))["reason"],
                         win_launcher.BAD_ICON)


class OverwriteTests(unittest.TestCase):
    def test_an_existing_file_is_refused(self):
        self.assertEqual(win_launcher.entry(launcher(exists=True))["reason"], win_launcher.OVERWRITE)

    def test_a_missing_file_flag_is_fine(self):
        self.assertTrue(win_launcher.entry(launcher())["ok"])


class EntriesTests(unittest.TestCase):
    def test_a_list_of_launchers_is_accepted(self):
        result = win_launcher.entries([launcher(), launcher(label="Word", argv=["xfreerdp", "/v:1.2.3.4"])])
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["entries"]), 2)

    def test_one_bad_launcher_refuses_them_all(self):
        result = win_launcher.entries([launcher(), launcher(label="Word", argv=[])])
        self.assertEqual(result["reason"], win_launcher.BAD_ARGV)
        self.assertEqual(result["entries"], [])

    def test_two_launchers_with_the_same_file_are_refused(self):
        result = win_launcher.entries([launcher(), launcher(label="calculator")])
        self.assertEqual(result["reason"], win_launcher.DUPLICATE)

    def test_entries_need_a_list(self):
        self.assertEqual(win_launcher.entries("Calculator")["reason"], win_launcher.NOT_A_LIST)

    def test_an_empty_list_is_accepted(self):
        self.assertTrue(win_launcher.entries([])["ok"])


class TextTests(unittest.TestCase):
    def setUp(self):
        self.item = win_launcher.entry(launcher())
        self.body = win_launcher.text(self.item)

    def test_it_is_a_desktop_entry(self):
        self.assertTrue(self.body.startswith("[Desktop Entry]\n"))
        self.assertIn("Type=Application\n", self.body)

    def test_it_carries_the_name(self):
        self.assertIn("Name=Calculator\n", self.body)

    def test_an_argument_with_spaces_is_quoted(self):
        item = win_launcher.entry(launcher(argv=["xfreerdp", "/app:program:C:\\Program Files\\calc.exe"]))
        self.assertIn('"/app:program:C:\\Program Files\\calc.exe"', win_launcher.text(item))

    def test_an_argument_without_spaces_is_left_alone(self):
        self.assertIn("/v:192.168.122.41 ", self.body)

    def test_it_does_not_open_a_terminal(self):
        self.assertIn("Terminal=false\n", self.body)

    def test_the_default_categories_are_remote(self):
        self.assertIn("Categories=" + win_launcher.DEFAULT_CATEGORIES + "\n", self.body)

    def test_a_comment_is_kept_when_given(self):
        item = win_launcher.entry(launcher(comment="Runs in the guest"))
        self.assertIn("Comment=Runs in the guest\n", win_launcher.text(item))

    def test_an_icon_line_appears_only_with_an_icon(self):
        self.assertNotIn("Icon=", self.body)
        with_icon = win_launcher.entry(launcher(icon="utilities-terminal"))
        self.assertIn("Icon=utilities-terminal\n", win_launcher.text(with_icon))

    def test_the_text_ends_with_one_newline(self):
        self.assertTrue(self.body.endswith("\n"))
        self.assertFalse(self.body.endswith("\n\n"))

    def test_text_needs_a_launcher_with_an_outcome(self):
        with self.assertRaises(ValueError):
            win_launcher.text({"label": "Calculator"})


class LineTests(unittest.TestCase):
    def test_a_refusal_is_one_line(self):
        text = win_launcher.line(win_launcher.entry(launcher(exists=True)))
        self.assertIn(win_launcher.OVERWRITE, text)
        self.assertNotIn("\n", text)

    def test_a_launcher_line_names_the_file(self):
        text = win_launcher.line(win_launcher.entry(launcher()))
        self.assertIn("calculator.desktop", text)

    def test_a_set_line_counts_the_entries(self):
        text = win_launcher.line(win_launcher.entries([launcher()]))
        self.assertIn("1", text)

    def test_a_refused_set_is_one_line(self):
        text = win_launcher.line(win_launcher.entries([launcher(argv=[])]))
        self.assertNotIn("\n", text)

    def test_a_line_needs_an_outcome(self):
        with self.assertRaises(ValueError):
            win_launcher.line({"label": "Calculator"})


class SlugTests(unittest.TestCase):
    def test_a_slug_is_lowercase_with_hyphens(self):
        self.assertEqual(win_launcher.slug("My  Big App"), "my-big-app")

    def test_a_slug_is_cut_at_forty_eight(self):
        self.assertEqual(len(win_launcher.slug("a" * 80)), 48)

    def test_a_slug_of_a_non_string_is_empty(self):
        self.assertEqual(win_launcher.slug(None), "")


if __name__ == "__main__":
    unittest.main()
