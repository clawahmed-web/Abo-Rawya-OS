"""What is playing, read from what the player actually says."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))

import media_state as owner  # noqa: E402


class StateTests(unittest.TestCase):
    def test_the_three_words_are_read(self):
        self.assertEqual(owner.state_from("Playing"), "playing")
        self.assertEqual(owner.state_from("paused\n"), "paused")
        self.assertEqual(owner.state_from("STOPPED"), "stopped")

    def test_anything_else_is_unknown(self):
        for bad in ("", "buffering", "no players found", "  "):
            with self.subTest(bad=bad):
                self.assertEqual(owner.state_from(bad), owner.UNKNOWN)

    def test_a_state_must_be_text(self):
        with self.assertRaises(ValueError):
            owner.state_from(None)


class MetadataTests(unittest.TestCase):
    def test_three_lines_become_a_track(self):
        track = owner.parse_metadata("Playing\nFairuz\nBeirut\n")
        self.assertEqual(track, {"state": "playing", "artist": "Fairuz", "title": "Beirut"})

    def test_a_short_answer_is_unknown_not_stopped(self):
        self.assertEqual(owner.parse_metadata("Playing\n"), {"state": owner.UNKNOWN, "artist": "", "title": ""})
        self.assertEqual(owner.parse_metadata(""), {"state": owner.UNKNOWN, "artist": "", "title": ""})

    def test_extra_lines_do_not_break_it(self):
        track = owner.parse_metadata("Paused\nArtist\nTitle\nignored\n")
        self.assertEqual(track["title"], "Title")


class ProgressTests(unittest.TestCase):
    def test_half_way(self):
        self.assertEqual(owner.progress(60_000_000, 120_000_000), 50)

    def test_what_cannot_be_measured_is_not_guessed(self):
        self.assertIsNone(owner.progress(1, 0))
        self.assertIsNone(owner.progress(200, 100))
        self.assertIsNone(owner.progress(-1, 100))
        self.assertIsNone(owner.progress("abc", 100))


class DescribeTests(unittest.TestCase):
    def test_the_line_names_the_state_and_the_track(self):
        line = owner.describe({"state": "playing", "artist": "Fairuz", "title": "Beirut"})
        self.assertIn("بيشتغل", line)
        self.assertIn("Beirut", line)
        self.assertIn("Fairuz", line)

    def test_a_track_without_a_title_says_only_the_state(self):
        self.assertEqual(owner.describe({"state": "paused", "artist": "", "title": ""}), "متوقف مؤقتًا")

    def test_an_unknown_state_still_says_so(self):
        self.assertIn("مش معروف", owner.describe({"state": "buffering"}))

    def test_a_line_needs_a_state(self):
        with self.assertRaises(ValueError):
            owner.describe({"title": "x"})


if __name__ == "__main__":
    unittest.main()
