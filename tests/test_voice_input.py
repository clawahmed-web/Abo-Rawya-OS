"""What a voice note has to be before it goes to be transcribed."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import voice_input as voice


def recording(**kwargs):
    base = {"mime": "audio/ogg", "bytes": 400000, "seconds": 30}
    base.update(kwargs)
    return base


class FormatTests(unittest.TestCase):
    def test_ogg_is_accepted(self):
        self.assertTrue(voice.plan(recording(mime="audio/ogg"))["send"])

    def test_wav_is_accepted(self):
        self.assertTrue(voice.plan(recording(mime="audio/wav"))["send"])

    def test_mp3_is_accepted(self):
        self.assertTrue(voice.plan(recording(mime="audio/mpeg"))["send"])

    def test_m4a_is_accepted(self):
        self.assertTrue(voice.plan(recording(mime="audio/mp4"))["send"])

    def test_webm_is_accepted(self):
        self.assertTrue(voice.plan(recording(mime="audio/webm"))["send"])

    def test_capitals_in_the_type_are_read(self):
        self.assertTrue(voice.plan(recording(mime="AUDIO/OGG"))["send"])

    def test_a_video_is_refused(self):
        self.assertEqual(voice.plan(recording(mime="video/mp4"))["state"], voice.REFUSED)

    def test_a_flac_is_refused(self):
        self.assertEqual(voice.plan(recording(mime="audio/flac"))["state"], voice.REFUSED)

    def test_the_refusal_names_the_accepted_formats(self):
        answer = voice.plan(recording(mime="audio/flac"))
        self.assertEqual(sorted(answer["accepted"]), sorted(voice.ALLOWED))

    def test_an_empty_type_is_refused(self):
        with self.assertRaises(ValueError):
            voice.plan(recording(mime=" "))


class LengthTests(unittest.TestCase):
    def test_a_short_recording_goes_as_it_is(self):
        self.assertEqual(voice.plan(recording(seconds=30))["state"], voice.OK)

    def test_a_long_recording_is_cut_to_the_limit(self):
        self.assertEqual(voice.plan(recording(seconds=300))["state"], voice.TRIMMED)

    def test_the_cut_keeps_the_limit(self):
        self.assertEqual(voice.plan(recording(seconds=300))["keep_seconds"], voice.MAX_SECONDS)

    def test_the_cut_says_what_is_dropped(self):
        self.assertEqual(voice.plan(recording(seconds=300))["drop_seconds"], 180)

    def test_a_recording_exactly_at_the_limit_goes(self):
        self.assertEqual(voice.plan(recording(seconds=voice.MAX_SECONDS))["state"], voice.OK)

    def test_a_long_recording_still_goes(self):
        self.assertTrue(voice.plan(recording(seconds=300))["send"])

    def test_a_zero_length_recording_is_refused(self):
        with self.assertRaises(ValueError):
            voice.plan(recording(seconds=0))

    def test_a_negative_length_is_refused(self):
        with self.assertRaises(ValueError):
            voice.plan(recording(seconds=-5))

    def test_a_length_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            voice.plan(recording(seconds="30"))


class SizeTests(unittest.TestCase):
    def test_an_empty_recording_is_refused(self):
        self.assertEqual(voice.plan(recording(bytes=0))["state"], voice.REFUSED)

    def test_a_recording_over_the_limit_is_refused(self):
        self.assertEqual(voice.plan(recording(bytes=voice.MAX_BYTES + 1))["state"],
                         voice.REFUSED)

    def test_the_limit_is_named(self):
        answer = voice.plan(recording(bytes=voice.MAX_BYTES + 1))
        self.assertEqual(answer["limit_bytes"], voice.MAX_BYTES)

    def test_a_recording_at_the_limit_is_accepted(self):
        self.assertTrue(voice.plan(recording(bytes=voice.MAX_BYTES))["send"])

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            voice.plan(recording(bytes=-1))

    def test_a_size_that_is_missing_is_refused(self):
        with self.assertRaises(ValueError):
            voice.plan({"mime": "audio/ogg", "seconds": 5})

    def test_details_that_are_not_a_mapping_are_refused(self):
        with self.assertRaises(ValueError):
            voice.plan("audio")


class DisclosureTests(unittest.TestCase):
    def test_the_disclosure_says_what_leaves(self):
        self.assertIn("الصوتي", voice.disclosure(recording())["what"])

    def test_the_disclosure_says_where_it_goes(self):
        self.assertIn("تحويل", voice.disclosure(recording())["where"])

    def test_the_disclosure_carries_the_length(self):
        self.assertEqual(voice.disclosure(recording(seconds=42))["seconds"], 42)

    def test_the_disclosure_carries_the_size(self):
        self.assertEqual(voice.disclosure(recording(bytes=1234))["bytes"], 1234)

    def test_the_disclosure_says_nothing_is_kept(self):
        self.assertFalse(voice.disclosure(recording())["kept"])

    def test_the_line_has_the_type_and_the_length(self):
        line = voice.disclosure(recording())["line"]
        self.assertIn("audio/ogg", line)
        self.assertIn("30", line)

    def test_the_disclosure_refuses_a_bad_recording(self):
        with self.assertRaises(ValueError):
            voice.disclosure({"mime": "audio/ogg"})


class ShapeTests(unittest.TestCase):
    def test_a_good_answer_carries_the_type(self):
        self.assertEqual(voice.plan(recording())["mime"], "audio/ogg")

    def test_a_refusal_does_not_ask_to_send(self):
        self.assertFalse(voice.plan(recording(mime="audio/flac"))["send"])

    def test_describe_reads_the_reason(self):
        self.assertIn("جاهز", voice.describe(voice.plan(recording())))

    def test_describe_explains_a_cut(self):
        self.assertIn("120", voice.describe(voice.plan(recording(seconds=300))))

    def test_describe_refuses_an_unknown_answer(self):
        with self.assertRaises(ValueError):
            voice.describe({"state": "maybe"})

    def test_the_module_touches_no_audio(self):
        source = (LIB / "voice_input.py").read_text(encoding="utf-8")
        for word in ("open(", "wave", "ffmpeg", "subprocess", "import socket"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
