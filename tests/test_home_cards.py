import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from home_cards import Card, attention, build, columns_for, describe

CARDS = [
    Card("health", "صحة النظام", "health_snapshot", "health", order=1,
         trouble=lambda value: isinstance(value, int) and value < 60),
    Card("programs", "البرامج المثبتة", "program_status", "programs", order=2),
    Card("disk", "المساحة الحرة", "free_space", "storage", order=3),
]


class Build(unittest.TestCase):
    def test_a_card_shows_what_its_owner_says(self):
        states = build(CARDS, {"health_snapshot": lambda: 92, "program_status": lambda: 41,
                               "free_space": lambda: "12 غ.ب"})
        self.assertTrue(all(s.known for s in states))
        self.assertEqual([s.value for s in states], [92, 41, "12 غ.ب"])

    def test_a_missing_owner_is_unknown_with_a_reason(self):
        states = build(CARDS, {"health_snapshot": lambda: 92})
        missing = [s for s in states if s.id == "programs"][0]
        self.assertFalse(missing.known)
        self.assertIn("program_status", missing.reason)
        self.assertIsNone(missing.value)

    def test_a_failing_owner_is_unknown_not_zero(self):
        def boom():
            raise OSError("no /proc")
        states = build(CARDS, {"health_snapshot": boom})
        self.assertFalse(states[0].known)
        self.assertIn("no /proc", states[0].reason)

    def test_none_is_unknown(self):
        states = build(CARDS, {"free_space": lambda: None})
        self.assertFalse([s for s in states if s.id == "disk"][0].known)

    def test_no_card_without_a_source(self):
        with self.assertRaises(ValueError):
            Card("x", "بلا مصدر", "  ")

    def test_readers_must_be_callables(self):
        with self.assertRaises(ValueError):
            build(CARDS, {"health_snapshot": 5})

    def test_order_follows_the_card(self):
        states = build(list(reversed(CARDS)), {"health_snapshot": lambda: 1})
        self.assertEqual([s.id for s in states], ["health", "programs", "disk"])


class Attention(unittest.TestCase):
    def test_unknown_and_trouble_need_a_look(self):
        states = build(CARDS, {"health_snapshot": lambda: 40, "program_status": lambda: 41})
        ids = [s.id for s in attention(states)]
        self.assertEqual(ids, ["health", "disk"])

    def test_healthy_page_is_quiet(self):
        states = build(CARDS, {"health_snapshot": lambda: 92, "program_status": lambda: 41,
                               "free_space": lambda: "12 غ.ب"})
        self.assertEqual(attention(states), ())


class Describe(unittest.TestCase):
    def test_unknown_line_names_the_reason(self):
        states = build(CARDS, {}, language="ar")
        self.assertIn("غير معروف", describe(states[0], "ar"))
        self.assertIn("health_snapshot", describe(states[0], "ar"))

    def test_known_line_shows_the_value(self):
        states = build(CARDS, {"health_snapshot": lambda: 92}, language="ar")
        self.assertIn("92", describe(states[0], "ar"))

    def test_the_line_is_in_the_language_asked_for(self):
        states = build(CARDS, {}, language="en")
        self.assertIn("Unknown", describe(states[0], "en"))
        self.assertNotIn("غير معروف", describe(states[0], "en"))

    def test_a_language_the_page_does_not_have_is_refused(self):
        with self.assertRaises(ValueError):
            build(CARDS, {}, language="klingon")


class Columns(unittest.TestCase):
    def test_narrow_window_keeps_one_card(self):
        self.assertEqual(columns_for(180), 1)

    def test_wide_window_fits_more(self):
        self.assertEqual(columns_for(700), 3)

    def test_never_zero(self):
        self.assertEqual(columns_for(0), 1)

    def test_bad_values_are_refused(self):
        with self.assertRaises(ValueError):
            columns_for(-1)
        with self.assertRaises(ValueError):
            columns_for(600, minimum=0)
