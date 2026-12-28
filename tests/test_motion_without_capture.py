"""The mascot plays reading and eating, and holds only the kind and the size."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import motion_without_capture as show


class KindTests(unittest.TestCase):
    def test_a_text_file_is_text(self):
        self.assertEqual(show.kind_of("notes.md"), "text")

    def test_a_picture_is_an_image(self):
        self.assertEqual(show.kind_of("photo.JPG"), "image")

    def test_a_film_is_video(self):
        self.assertEqual(show.kind_of("clip.mp4"), "video")

    def test_a_song_is_audio(self):
        self.assertEqual(show.kind_of("track.flac"), "audio")

    def test_a_pdf_is_a_document(self):
        self.assertEqual(show.kind_of("contract.pdf"), "document")

    def test_a_tar_is_an_archive(self):
        self.assertEqual(show.kind_of("bundle.tar"), "archive")

    def test_something_unknown_is_other(self):
        self.assertEqual(show.kind_of("data.xyz"), "other")

    def test_a_name_without_an_ending_is_other(self):
        self.assertEqual(show.kind_of("README"), "other")

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            show.kind_of("  ")

    def test_a_name_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            show.kind_of(7)


class BucketTests(unittest.TestCase):
    def test_a_tiny_file_is_tiny(self):
        self.assertEqual(show.bucket(10), "tiny")

    def test_a_few_megabytes_is_small(self):
        self.assertEqual(show.bucket(5 * 1024 * 1024), "small")

    def test_a_hundred_megabytes_is_medium(self):
        self.assertEqual(show.bucket(100 * 1024 * 1024), "medium")

    def test_a_couple_of_gigabytes_is_large(self):
        self.assertEqual(show.bucket(3 * 1024 * 1024 * 1024), "large")

    def test_a_size_below_nothing_is_refused(self):
        with self.assertRaises(ValueError):
            show.bucket(-1)

    def test_a_size_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            show.bucket("big")


class FactsTests(unittest.TestCase):
    def test_only_the_kind_and_the_size_come_back(self):
        self.assertEqual(set(show.facts("secret-plan.pdf", 900)), {"kind", "size"})

    def test_the_name_is_not_kept(self):
        self.assertNotIn("secret-plan.pdf", str(show.facts("secret-plan.pdf", 900)))

    def test_the_kind_is_read_from_the_name(self):
        self.assertEqual(show.facts("a.png", 1)["kind"], "image")


class MotionTests(unittest.TestCase):
    def test_a_document_makes_the_mascot_curious(self):
        self.assertEqual(show.motion_for("document"), "curiosity")

    def test_an_archive_makes_the_mascot_eat(self):
        self.assertEqual(show.motion_for("archive"), "eat")

    def test_something_unknown_makes_the_mascot_eat(self):
        self.assertEqual(show.motion_for("other"), "eat")

    def test_a_kind_nobody_knows_is_refused(self):
        with self.assertRaises(ValueError):
            show.motion_for("hologram")


class PlanTests(unittest.TestCase):
    def test_the_show_reads_nothing(self):
        self.assertFalse(show.plan("notes.md", 100)["reads_content"])

    def test_the_show_keeps_no_name(self):
        self.assertFalse(show.plan("notes.md", 100)["keeps_name"])

    def test_the_show_carries_the_kind_and_the_size(self):
        result = show.plan("photo.png", 10)
        self.assertEqual((result["kind"], result["size"]), ("image", "tiny"))

    def test_the_show_says_which_motion_it_plays(self):
        self.assertEqual(show.plan("bundle.zip", 10)["motion"], "eat")

    def test_a_consent_is_carried_but_not_needed_for_the_show(self):
        self.assertFalse(show.plan("notes.md", 10)["content_consent"])

    def test_a_consent_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            show.plan("notes.md", 10, consent_granted="yes")


class MayReadTests(unittest.TestCase):
    def test_without_a_consent_nothing_is_opened(self):
        self.assertFalse(show.may_read(False)["reads_content"])

    def test_without_a_consent_the_answer_is_refused(self):
        self.assertEqual(show.may_read(False)["state"], show.REFUSED)

    def test_with_a_consent_the_file_may_be_read(self):
        self.assertTrue(show.may_read(True)["reads_content"])

    def test_a_consent_that_is_not_yes_or_no_is_refused(self):
        with self.assertRaises(ValueError):
            show.may_read(1)


class DescribeTests(unittest.TestCase):
    def test_a_show_is_reported(self):
        self.assertTrue(show.describe(show.plan("a.txt", 1)).startswith("Done:"))

    def test_a_refusal_is_reported(self):
        self.assertTrue(show.describe(show.may_read(False)).startswith("Nothing changed:"))

    def test_a_foreign_result_is_refused(self):
        with self.assertRaises(ValueError):
            show.describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
