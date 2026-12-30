"""Finding an old line in the conversation, on this machine."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import chat_search as search


def line(text, role="user", ts="", item_id=None):
    message = {"text": text, "role": role, "ts": ts}
    if item_id is not None:
        message["id"] = item_id
    return message


HISTORY = [
    line("التوكن بتاع الواكر مش كفاية للـ deploy", ts="2026-12-28T10:00:00"),
    line("جربت الـ deploy تاني والنتيجة زي ما هي", role="assistant", ts="2026-12-28T10:05:00"),
    line("الباتش الجديد فيه ٤١ تست", ts="2026-12-29T09:00:00"),
    line("النتيجة النهائية إن الـ deploy محتاج توكن جديد", ts="2026-12-29T12:00:00"),
]


class NormalizeTests(unittest.TestCase):
    def test_diacritics_are_dropped(self):
        self.assertEqual(search.normalize("كَتَبَ"), search.normalize("كتب"))

    def test_tatweel_is_dropped(self):
        self.assertEqual(search.normalize("كتـــاب"), "كتاب")

    def test_alef_with_hamza_reads_as_alef(self):
        self.assertEqual(search.normalize("أحمد"), search.normalize("احمد"))

    def test_alef_with_madda_reads_as_alef(self):
        self.assertEqual(search.normalize("آخر"), search.normalize("اخر"))

    def test_alef_wasla_reads_as_alef(self):
        self.assertEqual(search.normalize("ٱلبيت"), search.normalize("البيت"))

    def test_alef_maqsura_reads_as_ya(self):
        self.assertEqual(search.normalize("على"), search.normalize("علي"))

    def test_ta_marbuta_reads_as_ha(self):
        self.assertEqual(search.normalize("ورقة"), search.normalize("ورقه"))

    def test_latin_is_lowered(self):
        self.assertEqual(search.normalize("Deploy"), "deploy")

    def test_extra_spaces_collapse(self):
        self.assertEqual(search.normalize("  deploy   تاني "), "deploy تاني")

    def test_non_text_is_refused(self):
        with self.assertRaises(ValueError):
            search.normalize(5)


class WordsTests(unittest.TestCase):
    def test_words_are_split(self):
        self.assertEqual(search.words("توكن جديد"), ["توكن", "جديد"])

    def test_empty_words_are_dropped(self):
        self.assertEqual(search.words("   "), [])

    def test_words_carry_the_normalized_form(self):
        self.assertEqual(search.words("أحمد"), ["احمد"])


class MatchTests(unittest.TestCase):
    def test_one_word_finds_its_line(self):
        found = search.find(HISTORY, "توكن")
        self.assertEqual(found["count"], 2)

    def test_every_word_of_the_query_is_required(self):
        found = search.find(HISTORY, "توكن كفاية")
        self.assertEqual(found["count"], 1)

    def test_a_missing_word_means_no_hit(self):
        self.assertEqual(search.find(HISTORY, "توكن كفاية جدا")["count"], 0)

    def test_a_different_alef_still_matches(self):
        self.assertEqual(search.find(HISTORY, "أحمد")["count"], 0)
        self.assertEqual(search.find(HISTORY, "الباتش")["count"], 1)

    def test_diacritics_do_not_block_a_match(self):
        self.assertEqual(search.find(HISTORY, "الْبَاتْش")["count"], 1)

    def test_latin_case_does_not_block_a_match(self):
        self.assertEqual(search.find(HISTORY, "DEPLOY")["count"], 3)

    def test_an_empty_history_finds_nothing(self):
        self.assertEqual(search.find([], "توكن")["count"], 0)

    def test_nothing_leaves_the_machine(self):
        self.assertTrue(search.find(HISTORY, "توكن")["local"])

    def test_the_query_comes_back_normalized(self):
        self.assertEqual(search.find(HISTORY, "الْبَاتْش")["query"], "الباتش")


class RankingTests(unittest.TestCase):
    def test_more_hits_inside_a_line_comes_first(self):
        history = [
            line("الـ deploy رجع تاني", item_id="once", ts="2026-12-29T10:00:00"),
            line("الـ deploy فشل، وبعدها deploy نجح", item_id="twice", ts="2026-12-28T10:00:00"),
        ]
        found = search.find(history, "deploy")
        self.assertEqual(found["hits"][0]["id"], "twice")

    def test_the_newer_line_comes_first_on_a_tie(self):
        history = [
            line("الباتش خلص", ts="2026-12-28T10:00:00", item_id="old"),
            line("الباتش الجديد", ts="2026-12-29T10:00:00", item_id="new"),
        ]
        found = search.find(history, "الباتش")
        self.assertEqual(found["hits"][0]["id"], "new")

    def test_a_line_with_more_of_the_query_wins(self):
        history = [
            line("توكن جديد", item_id="one", ts="2026-12-29T10:00:00"),
            line("توكن", item_id="two", ts="2026-12-28T10:00:00"),
        ]
        found = search.find(history, "توكن جديد")
        self.assertEqual([hit["id"] for hit in found["hits"]], ["one"])

    def test_the_score_carries_the_words_and_the_hits(self):
        found = search.find(HISTORY, "deploy")
        self.assertEqual(found["hits"][0]["score"], [1, 1])

    def test_the_score_counts_every_hit_in_the_line(self):
        history = [line("deploy فشل، وبعدها deploy نجح")]
        self.assertEqual(search.find(history, "deploy")["hits"][0]["score"], [1, 2])


class SnippetTests(unittest.TestCase):
    def test_a_short_line_comes_whole(self):
        found = search.find([line("توكن جديد")], "توكن")
        self.assertEqual(found["hits"][0]["snippet"], "توكن جديد")

    def test_a_long_line_is_cut_around_the_match(self):
        long_line = " ".join(["كلمة"] * 40) + " توكن " + " ".join(["كلمة"] * 40)
        found = search.find([line(long_line)], "توكن")
        snippet = found["hits"][0]["snippet"]
        self.assertIn("توكن", snippet)
        self.assertTrue(snippet.startswith("…"))
        self.assertTrue(snippet.endswith("…"))
        self.assertLess(len(snippet.split()), 20)

    def test_a_match_at_the_start_is_not_cut_before_it(self):
        long_line = "توكن " + " ".join(["كلمة"] * 40)
        snippet = search.find([line(long_line)], "توكن")["hits"][0]["snippet"]
        self.assertFalse(snippet.startswith("…"))
        self.assertTrue(snippet.endswith("…"))


class LimitTests(unittest.TestCase):
    def test_the_default_keeps_twenty(self):
        history = [line("توكن {}".format(index)) for index in range(30)]
        found = search.find(history, "توكن")
        self.assertEqual(found["shown"], search.DEFAULT_LIMIT)
        self.assertTrue(found["cut"])

    def test_a_limit_is_respected(self):
        history = [line("توكن {}".format(index)) for index in range(10)]
        self.assertEqual(search.find(history, "توكن", limit=3)["shown"], 3)

    def test_no_cut_when_everything_fits(self):
        self.assertFalse(search.find(HISTORY, "توكن", limit=5)["cut"])

    def test_a_limit_of_zero_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, "توكن", limit=0)

    def test_a_limit_above_fifty_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, "توكن", limit=51)

    def test_a_limit_of_text_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, "توكن", limit="20")

    def test_a_limit_of_true_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, "توكن", limit=True)


class RefusalTests(unittest.TestCase):
    def test_an_empty_query_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, "")

    def test_a_query_of_spaces_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, "   ")

    def test_a_query_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(HISTORY, 7)

    def test_a_line_without_text_is_refused(self):
        with self.assertRaises(ValueError):
            search.find([{"role": "user"}], "توكن")

    def test_a_line_that_is_not_a_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            search.find(["توكن"], "توكن")

    def test_a_history_that_is_not_a_list_is_refused(self):
        with self.assertRaises(ValueError):
            search.find("توكن", "توكن")


class LineTests(unittest.TestCase):
    def test_the_line_for_nothing(self):
        self.assertEqual(search.describe(0, []), "مفيش رسالة على الجهاز فيها الكلام ده كله.")

    def test_the_line_for_one(self):
        self.assertEqual(search.describe(1, [{}]), "لقيت رسالة واحدة.")

    def test_the_line_for_many(self):
        self.assertEqual(search.describe(3, [{}, {}, {}]), "لقيت 3 رسالة.")

    def test_the_line_says_when_it_cut(self):
        self.assertEqual(search.describe(7, [{}, {}]), "لقيت 7 رسالة، بأول 2 منهم.")

    def test_the_answer_carries_the_line(self):
        self.assertIn("رسالة", search.find(HISTORY, "توكن")["line"])


class SourceTests(unittest.TestCase):
    def test_the_module_opens_no_network(self):
        source = (LIB / "chat_search.py").read_text(encoding="utf-8")
        for name in ("import socket", "urllib", "http", "requests", "subprocess", "open("):
            self.assertNotIn(name, source)

    def test_the_module_imports_only_re(self):
        source = (LIB / "chat_search.py").read_text(encoding="utf-8")
        self.assertIn("import re", source)


if __name__ == "__main__":
    unittest.main()
