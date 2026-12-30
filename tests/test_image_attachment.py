"""What an image has to be before the engine will send it."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import image_attachment as images


def image(**kwargs):
    base = {"mime": "image/png", "bytes": 500000, "width": 1280, "height": 720}
    base.update(kwargs)
    return base


class FormatTests(unittest.TestCase):
    def test_png_is_accepted(self):
        self.assertTrue(images.plan(image(mime="image/png"))["send"])

    def test_jpeg_is_accepted(self):
        self.assertTrue(images.plan(image(mime="image/jpeg"))["send"])

    def test_webp_is_accepted(self):
        self.assertTrue(images.plan(image(mime="image/webp"))["send"])

    def test_capitals_in_the_type_are_read(self):
        self.assertTrue(images.plan(image(mime="IMAGE/PNG"))["send"])

    def test_a_gif_is_refused(self):
        self.assertEqual(images.plan(image(mime="image/gif"))["state"], images.REFUSED)

    def test_an_svg_is_refused(self):
        self.assertEqual(images.plan(image(mime="image/svg+xml"))["state"], images.REFUSED)

    def test_a_pdf_is_refused(self):
        self.assertEqual(images.plan(image(mime="application/pdf"))["state"], images.REFUSED)

    def test_the_refusal_names_the_accepted_formats(self):
        answer = images.plan(image(mime="image/gif"))
        self.assertEqual(sorted(answer["accepted"]), sorted(images.ALLOWED))

    def test_an_empty_type_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(mime="  "))


class SizeTests(unittest.TestCase):
    def test_a_small_image_goes_as_it_is(self):
        self.assertEqual(images.plan(image(bytes=1000))["state"], images.OK)

    def test_the_limit_is_named(self):
        answer = images.plan(image(bytes=images.MAX_BYTES + 1))
        self.assertEqual(answer["limit_bytes"], images.MAX_BYTES)

    def test_an_image_over_the_limit_is_refused(self):
        self.assertEqual(images.plan(image(bytes=images.MAX_BYTES + 1))["state"], images.REFUSED)

    def test_an_image_exactly_at_the_limit_is_accepted(self):
        self.assertTrue(images.plan(image(bytes=images.MAX_BYTES))["send"])

    def test_an_empty_file_is_refused(self):
        self.assertEqual(images.plan(image(bytes=0))["state"], images.REFUSED)

    def test_a_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(bytes=-1))

    def test_a_size_that_is_not_a_whole_number_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(bytes=1.5))

    def test_a_size_that_is_missing_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan({"mime": "image/png", "width": 10, "height": 10})


class PixelTests(unittest.TestCase):
    def test_a_wide_picture_is_scaled(self):
        self.assertEqual(images.plan(image(width=8000, height=1000))["state"], images.SCALED)

    def test_the_scale_brings_the_long_side_under_the_limit(self):
        answer = images.plan(image(width=8192, height=1024))
        self.assertLessEqual(answer["width"], images.MAX_SIDE)

    def test_a_tall_picture_is_scaled(self):
        self.assertEqual(images.plan(image(width=1000, height=9000))["state"], images.SCALED)

    def test_a_picture_with_too_many_pixels_is_scaled(self):
        self.assertEqual(images.plan(image(width=4000, height=4000))["state"], images.SCALED)

    def test_the_scale_brings_the_pixels_under_the_limit(self):
        answer = images.plan(image(width=4000, height=4000))
        self.assertLessEqual(answer["width"] * answer["height"], images.MAX_PIXELS)

    def test_a_picture_inside_both_limits_is_not_scaled(self):
        self.assertEqual(images.plan(image(width=1920, height=1080))["factor"], 1.0)

    def test_the_scale_is_a_factor_not_a_size(self):
        answer = images.plan(image(width=8192, height=1024))
        self.assertLess(answer["factor"], 1.0)

    def test_the_plan_carries_the_new_size(self):
        answer = images.plan(image(width=8192, height=1024))
        self.assertIn("width", answer)

    def test_a_scaled_picture_still_goes(self):
        self.assertTrue(images.plan(image(width=8192, height=1024))["send"])

    def test_a_zero_side_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(width=0))

    def test_a_negative_side_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(height=-5))

    def test_a_side_that_is_not_a_number_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(width="1280"))

    def test_a_true_side_is_refused(self):
        with self.assertRaises(ValueError):
            images.plan(image(width=True))

    def test_a_scale_factor_is_computed_on_its_own(self):
        self.assertEqual(images.scale_for(1000, 1000), 1.0)

    def test_a_scale_factor_for_a_huge_picture_is_under_one(self):
        self.assertLess(images.scale_for(20000, 20000), 0.5)


class DetailsTests(unittest.TestCase):
    def test_the_details_come_back_clean(self):
        clean = images.details(image(mime="IMAGE/PNG"))
        self.assertEqual(clean["mime"], "image/png")

    def test_a_picture_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            images.details("picture")

    def test_a_missing_width_is_refused(self):
        with self.assertRaises(ValueError):
            images.details({"mime": "image/png", "bytes": 10, "height": 10})


class ShapeTests(unittest.TestCase):
    def test_a_good_answer_carries_its_type(self):
        self.assertEqual(images.plan(image())["mime"], "image/png")

    def test_a_good_answer_carries_its_size(self):
        answer = images.plan(image())
        self.assertEqual((answer["width"], answer["height"]), (1280, 720))

    def test_a_refusal_does_not_ask_to_send(self):
        self.assertFalse(images.plan(image(mime="image/gif"))["send"])

    def test_describe_reads_the_reason(self):
        self.assertIn("جاهزة", images.describe(images.plan(image())))

    def test_describe_refuses_an_unknown_answer(self):
        with self.assertRaises(ValueError):
            images.describe({"state": "maybe"})

    def test_the_module_opens_nothing(self):
        source = (LIB / "image_attachment.py").read_text(encoding="utf-8")
        for word in ("open(", "PIL", "import socket", "subprocess"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
