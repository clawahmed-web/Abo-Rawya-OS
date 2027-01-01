"""What the programs window shows, checked without a window."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import programs_view


def row(name, state, **extra):
    out = {"name": name, "state": state}
    out.update(extra)
    return out


class ArabicNumbers(unittest.TestCase):
    def test_digits_are_arabic_indic(self):
        self.assertEqual(programs_view.arabic_digits(0), "٠")
        self.assertEqual(programs_view.arabic_digits(12), "١٢")

    def test_a_count_is_a_whole_number(self):
        for bad in ("4", 4.0, None):
            with self.assertRaises(ValueError):
                programs_view.arabic_digits(bad)

    def test_a_count_is_not_negative(self):
        with self.assertRaises(ValueError):
            programs_view.arabic_digits(-1)

    def test_arabic_plural_for_one_two_small_and_large(self):
        self.assertEqual(programs_view.programs_word(1, "ar"), "برنامج واحد")
        self.assertEqual(programs_view.programs_word(2, "ar"), "برنامجين")
        self.assertEqual(programs_view.programs_word(4, "ar"), "٤ برامج")
        # Eleven and up takes the singular accusative: ١٢ برنامجًا.
        self.assertEqual(programs_view.programs_word(12, "ar"), "١٢ برنامجًا")
        self.assertEqual(programs_view.programs_word(47, "ar"), "٤٧ برنامجًا")


class Header(unittest.TestCase):
    def test_header_names_every_state_that_exists(self):
        rows = [
            row("firefox", "installed"),
            row("libreoffice", "installed"),
            row("gimp", "installed"),
            row("vlc", "installed"),
            row("steam", "available"),
            row("obs", "available"),
            row("wine", "available"),
            row("waydroid", "available"),
            row("kdenlive", "missing"),
            row("inkscape", "unknown"),
        ]
        self.assertEqual(
            programs_view.counts_line(rows, "ar"),
            "البرامج: ١٠ — مثبّتة: ٤ — متاحة: ٤ — مش موجودة: ١ — مش معروفة: ١",
        )

    def test_a_zero_count_is_not_printed(self):
        rows = [row("firefox", "installed"), row("gimp", "installed")]
        line = programs_view.counts_line(rows, "ar")
        self.assertEqual(line, "البرامج: ٢ — مثبّتة: ٢")
        self.assertNotIn("متاحة", line)
        self.assertNotIn("٠", line)

    def test_an_empty_list_says_zero_programs_and_nothing_else(self):
        self.assertEqual(programs_view.counts_line([], "ar"), "البرامج: ٠")

    def test_header_order_does_not_follow_the_rows(self):
        rows = [row("a", "unknown"), row("b", "installed")]
        self.assertEqual(
            programs_view.counts_line(rows, "ar"),
            "البرامج: ٢ — مثبّتة: ١ — مش معروفة: ١",
        )

    def test_the_counts_add_up_to_the_number_of_programs(self):
        rows = [
            row("a", "installed"),
            row("b", "available"),
            row("c", "missing"),
            row("d", "unknown"),
            row("e", "blocked"),
        ]
        counts = programs_view.screen(rows, "ar")["counts"]
        self.assertEqual(sum(counts.values()), len(rows))


class English(unittest.TestCase):
    def test_english_is_the_default(self):
        rows = [row("firefox", "installed"), row("gimp", "available"), row("x", "unknown")]
        self.assertEqual(programs_view.screen(rows)["header"],
                         "3 programs — 1 installed — 1 available — 1 unknown")

    def test_one_program_is_singular(self):
        self.assertEqual(programs_view.programs_word(1), "1 program")
        self.assertEqual(programs_view.programs_word(5), "5 programs")

    def test_english_labels(self):
        for state, label in (("installed", "Installed"), ("available", "Available"),
                             ("missing", "Not installed"), ("unknown", "Unknown"),
                             ("blocked", "Blocked")):
            self.assertEqual(programs_view.row_view(row("x", state))["label"], label)

    def test_english_writes_its_own_digits(self):
        self.assertEqual(programs_view.counts_line([row("a", "installed")]), "1 program — 1 installed")

    def test_arabic_still_works_and_keeps_its_digits(self):
        self.assertEqual(programs_view.counts_line([row("a", "installed")], "ar"),
                         "البرامج: ١ — مثبّتة: ١")

    def test_an_unknown_language_is_refused(self):
        with self.assertRaises(ValueError):
            programs_view.screen([], "klingon")


class Rows(unittest.TestCase):
    def test_every_state_gets_its_own_label_and_tone(self):
        expected = {
            "installed": ("مثبّت", "ok"),
            "available": ("متاح", "warn"),
            "missing": ("مش موجود", "neutral"),
            "unknown": ("مش معروف", "neutral"),
            "blocked": ("موقوف", "warn"),
        }
        for state, (label, tone) in expected.items():
            view = programs_view.row_view(row("x", state), "ar")
            self.assertEqual((view["label"], view["tone"]), (label, tone))

    def test_a_sixth_state_is_refused_not_coloured(self):
        with self.assertRaises(ValueError):
            programs_view.row_view(row("x", "probably-fine"))

    def test_a_row_without_a_name_is_refused(self):
        for bad in ({"state": "installed"}, {"name": "  ", "state": "installed"}):
            with self.assertRaises(ValueError):
                programs_view.row_view(bad)

    def test_a_row_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            programs_view.row_view(["firefox", "installed"])

    def test_the_reason_travels_with_the_row_that_has_one(self):
        view = programs_view.row_view(row("x", "unknown", reason="الأمر ما رجعش إجابة"))
        self.assertEqual(view["reason"], "الأمر ما رجعش إجابة")
        self.assertNotIn("reason", programs_view.row_view(row("y", "installed")))

    def test_the_order_is_the_order_that_was_asked(self):
        rows = [row("z", "installed"), row("a", "missing"), row("m", "available")]
        self.assertEqual([r["name"] for r in programs_view.screen(rows, "ar")["rows"]], ["z", "a", "m"])

    def test_a_row_does_not_carry_a_colour(self):
        view = programs_view.row_view(row("x", "installed"))
        self.assertNotIn("#", str(view))
        self.assertEqual(sorted(view), ["dot", "label", "name", "state", "tone"])

    def test_only_a_program_that_is_not_there_is_hollow(self):
        # A shape is a meaning, so the view model names it: the one state that says
        # "this is not on the machine" is the ring, and every other state is filled.
        shapes = {state: programs_view.row_view(row("x", state))["dot"]
                  for state in ("installed", "available", "missing", "unknown", "blocked")}
        self.assertEqual(shapes.pop("missing"), "hollow")
        self.assertEqual(set(shapes.values()), {"filled"})


class Screen(unittest.TestCase):
    def test_the_screen_answers_the_header_and_the_rows_together(self):
        rows = [row("firefox", "installed"), row("inkscape", "unknown")]
        out = programs_view.screen(rows, "ar")
        self.assertEqual(out["header"], "البرامج: ٢ — مثبّتة: ١ — مش معروفة: ١")
        self.assertEqual([r["name"] for r in out["rows"]], ["firefox", "inkscape"])
        self.assertEqual(out["counts"]["installed"], 1)

    def test_rows_that_are_not_a_list_are_refused(self):
        with self.assertRaises(ValueError):
            programs_view.screen("firefox")


if __name__ == "__main__":
    unittest.main()
