"""One message out of what the owner put in the chat box."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import chat_message as chat


def a_file(text="سطر", name="note.md", size=40):
    return {"name": name, "size": size, "read": lambda _name: text}


def an_image(**kwargs):
    base = {"mime": "image/png", "bytes": 400000, "width": 800, "height": 600}
    base.update(kwargs)
    return base


def a_voice(**kwargs):
    base = {"mime": "audio/ogg", "bytes": 400000, "seconds": 30}
    base.update(kwargs)
    return base


class TextOnlyTests(unittest.TestCase):
    def test_a_typed_line_goes(self):
        answer = chat.build("اسأل عن الطقس")
        self.assertTrue(answer["send"])
        self.assertEqual(answer["message"]["content"], "اسأل عن الطقس")

    def test_the_role_is_user(self):
        self.assertEqual(chat.build("سؤال")["message"]["role"], "user")

    def test_the_text_is_trimmed(self):
        self.assertEqual(chat.build("  سؤال  ")["message"]["content"], "سؤال")

    def test_an_empty_box_sends_nothing(self):
        answer = chat.build("")
        self.assertFalse(answer["send"])
        self.assertIsNone(answer["message"])

    def test_a_box_of_spaces_sends_nothing(self):
        self.assertFalse(chat.build("   ")["send"])

    def test_a_box_with_nothing_at_all_sends_nothing(self):
        self.assertFalse(chat.build()["send"])

    def test_nothing_to_send_says_so(self):
        self.assertEqual(chat.build("")["reason"], chat.EMPTY)

    def test_text_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            chat.build(5)


class FileTests(unittest.TestCase):
    def test_a_readable_file_goes(self):
        answer = chat.build(file=a_file("سطر"))
        self.assertTrue(answer["send"])
        self.assertEqual(answer["parts"][0]["kind"], "file")

    def test_the_file_comes_after_the_typed_line(self):
        answer = chat.build("شوف الملف", file=a_file("سطر"))
        content = answer["message"]["content"]
        self.assertTrue(content.startswith("شوف الملف"))
        self.assertIn("note.md", content)

    def test_a_file_of_a_type_we_do_not_read_is_named(self):
        answer = chat.build("سؤال", file=a_file(name="photo.heic"))
        self.assertEqual(answer["refused"][0]["kind"], "file")
        self.assertEqual(answer["refused"][0]["name"], "photo.heic")

    def test_a_file_that_is_too_big_is_refused(self):
        answer = chat.build("سؤال", file=a_file(size=3 * 1024 * 1024))
        self.assertEqual(answer["refused"][0]["kind"], "file")

    def test_a_refused_file_does_not_swallow_the_text(self):
        answer = chat.build("سؤال", file=a_file(size=3 * 1024 * 1024))
        self.assertTrue(answer["send"])
        self.assertEqual(answer["message"]["content"], "سؤال")

    def test_a_cut_file_says_it_was_cut(self):
        answer = chat.build(file=a_file("ا" * 9000))
        self.assertTrue(answer["parts"][0]["truncated"])
        self.assertIn("مقصوص", answer["message"]["content"])

    def test_the_reader_is_not_called_when_the_file_is_refused(self):
        called = []
        part = {"name": "photo.heic", "size": 10, "read": lambda _n: called.append(1)}
        chat.build(file=part)
        self.assertEqual(called, [])

    def test_a_file_part_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            chat.build(file="note.md")


class ImageTests(unittest.TestCase):
    def test_a_small_image_goes(self):
        answer = chat.build("شوف الصورة", image=an_image())
        self.assertTrue(answer["send"])
        self.assertEqual(answer["parts"][0]["kind"], "image")

    def test_a_big_image_is_scaled_and_goes(self):
        answer = chat.build("شوف", image=an_image(width=8000, height=6000))
        self.assertEqual(answer["parts"][0]["kind"], "image")
        self.assertLess(answer["parts"][0]["factor"], 1.0)

    def test_a_type_we_do_not_take_is_named(self):
        answer = chat.build("شوف", image=an_image(mime="image/gif"))
        self.assertEqual(answer["refused"][0]["kind"], "image")
        self.assertTrue(answer["refused"][0]["reason"])

    def test_an_image_over_the_size_is_refused(self):
        answer = chat.build("شوف", image=an_image(bytes=3 * 1024 * 1024))
        self.assertEqual(answer["refused"][0]["kind"], "image")

    def test_a_refused_image_does_not_swallow_the_text(self):
        answer = chat.build("شوف", image=an_image(mime="image/gif"))
        self.assertTrue(answer["send"])

    def test_the_message_names_the_image(self):
        content = chat.build(image=an_image())["message"]["content"]
        self.assertIn("image", content)

    def test_an_image_part_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            chat.build(image="صورة")


class VoiceTests(unittest.TestCase):
    def test_a_short_note_goes(self):
        answer = chat.build(voice=a_voice())
        self.assertTrue(answer["send"])
        self.assertEqual(answer["parts"][0]["kind"], "voice")

    def test_a_long_note_goes_cut(self):
        answer = chat.build(voice=a_voice(seconds=300))
        self.assertEqual(answer["parts"][0]["seconds"], 120)

    def test_a_format_we_do_not_take_is_named(self):
        answer = chat.build(voice=a_voice(mime="audio/flac"))
        self.assertEqual(answer["refused"][0]["kind"], "voice")

    def test_a_note_over_the_size_is_refused(self):
        answer = chat.build(voice=a_voice(bytes=20 * 1024 * 1024))
        self.assertEqual(answer["refused"][0]["kind"], "voice")

    def test_a_refused_note_does_not_swallow_the_text(self):
        self.assertTrue(chat.build("سؤال", voice=a_voice(mime="audio/flac"))["send"])

    def test_the_message_names_the_voice(self):
        self.assertIn("voice", chat.build(voice=a_voice())["message"]["content"])

    def test_a_voice_part_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            chat.build(voice=5)


class EverythingTogetherTests(unittest.TestCase):
    def test_all_four_parts_go_in_one_message(self):
        answer = chat.build("اسمع", file=a_file(), image=an_image(), voice=a_voice())
        self.assertEqual([part["kind"] for part in answer["parts"]], ["file", "image", "voice"])
        self.assertEqual(answer["refused"], [])

    def test_one_refusal_leaves_the_other_two(self):
        answer = chat.build("اسمع", image=an_image(mime="image/gif"), voice=a_voice())
        self.assertEqual([part["kind"] for part in answer["parts"]], ["voice"])
        self.assertEqual(len(answer["refused"]), 1)

    def test_all_refused_and_no_text_sends_nothing(self):
        answer = chat.build(image=an_image(mime="image/gif"), voice=a_voice(mime="audio/flac"))
        self.assertFalse(answer["send"])
        self.assertIsNone(answer["message"])
        self.assertEqual(len(answer["refused"]), 2)

    def test_all_refused_but_text_sends_the_text(self):
        answer = chat.build("سؤال", image=an_image(mime="image/gif"))
        self.assertTrue(answer["send"])

    def test_a_name_that_is_not_an_attachment_is_refused(self):
        with self.assertRaises(ValueError):
            chat.build("سؤال", video=a_voice())

    def test_none_means_the_part_was_not_given(self):
        answer = chat.build("سؤال", file=None, image=None, voice=None)
        self.assertEqual(answer["parts"], [])
        self.assertEqual(answer["refused"], [])


class LineTests(unittest.TestCase):
    def test_the_line_for_nothing(self):
        self.assertEqual(chat.describe(0, []), "مفيش حاجة تتبعت: كل اللي في الخانة اترفض.")

    def test_the_line_counts_the_parts(self):
        self.assertIn("2", chat.describe(2, []))

    def test_the_line_mentions_a_refusal(self):
        self.assertIn("مرفوض", chat.describe(1, [{"kind": "image"}]))

    def test_the_answer_carries_a_line(self):
        self.assertTrue(chat.build("سؤال")["line"])

    def test_the_answer_line_mentions_the_refusal(self):
        self.assertIn("مرفوض", chat.build("سؤال", image=an_image(mime="image/gif"))["line"])


class SourceTests(unittest.TestCase):
    def test_the_module_opens_no_network(self):
        source = (LIB / "chat_message.py").read_text(encoding="utf-8")
        for name in ("import socket", "urllib", "http", "requests", "subprocess", "open("):
            self.assertNotIn(name, source)

    def test_the_module_uses_the_three_checks(self):
        source = (LIB / "chat_message.py").read_text(encoding="utf-8")
        for name in ("chat_attachment", "image_attachment", "voice_input"):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
