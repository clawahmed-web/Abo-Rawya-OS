"""A hundred templates, twenty in each group, each one found by its name."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import template_catalog as catalog


class CatalogueTests(unittest.TestCase):
    def test_the_catalogue_holds_a_hundred_templates(self):
        self.assertEqual(catalog.count(), 100)

    def test_every_template_passes_the_check(self):
        self.assertEqual(len(catalog.templates()), 100)

    def test_every_id_is_used_once(self):
        ids = [item["id"] for item in catalog.templates()]
        self.assertEqual(len(set(ids)), 100)

    def test_there_are_five_groups(self):
        self.assertEqual(len(catalog.groups()), 5)

    def test_each_group_holds_twenty(self):
        for group in catalog.GROUPS:
            self.assertEqual(len(catalog.by_group(group)), 20)

    def test_the_group_counts_add_up(self):
        self.assertEqual(sum(item["count"] for item in catalog.groups()), 100)

    def test_every_group_has_a_name_in_both_languages(self):
        for item in catalog.groups():
            self.assertTrue(item["name_ar"])
            self.assertTrue(item["name_en"])

    def test_every_template_has_a_name_in_both_languages(self):
        for item in catalog.templates():
            self.assertTrue(item["name_ar"].strip())
            self.assertTrue(item["name_en"].strip())

    def test_an_id_starts_with_its_group(self):
        for item in catalog.templates():
            self.assertTrue(item["id"].startswith(item["group"] + "-"))

    def test_every_template_has_at_least_one_block(self):
        for item in catalog.templates():
            self.assertTrue(item["blocks"])

    def test_every_block_is_one_the_catalogue_knows(self):
        for item in catalog.templates():
            for block in item["blocks"]:
                self.assertIn(block, catalog.BLOCKS)

    def test_every_template_has_a_page_count(self):
        for item in catalog.templates():
            self.assertGreaterEqual(item["pages"], 1)


class GroupTests(unittest.TestCase):
    def test_a_group_cannot_be_invented(self):
        with self.assertRaises(ValueError):
            catalog.by_group("cooking")

    def test_a_group_returns_only_its_own_templates(self):
        for item in catalog.by_group("media"):
            self.assertEqual(item["group"], "media")


class GetTests(unittest.TestCase):
    def test_a_known_id_returns_its_template(self):
        first = catalog.templates()[0]
        self.assertEqual(catalog.get(first["id"])["name_ar"], first["name_ar"])

    def test_an_unknown_id_returns_nothing(self):
        self.assertIsNone(catalog.get("business-99"))

    def test_an_empty_id_is_refused(self):
        with self.assertRaises(ValueError):
            catalog.get("  ")

    def test_an_id_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            catalog.get(12)


class SearchTests(unittest.TestCase):
    def test_an_arabic_name_is_found(self):
        found = catalog.search("سيرة ذاتية")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["group"], "personal")

    def test_an_english_name_is_found_regardless_of_case(self):
        self.assertTrue(catalog.search("resume"))

    def test_part_of_a_name_is_enough(self):
        self.assertGreaterEqual(len(catalog.search("عرض")), 3)

    def test_a_search_with_nothing_found_is_empty(self):
        self.assertEqual(catalog.search("submarine"), [])

    def test_an_empty_search_is_refused(self):
        with self.assertRaises(ValueError):
            catalog.search("   ")

    def test_a_search_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            catalog.search(7)


class CheckTests(unittest.TestCase):
    def test_a_template_without_an_id_is_refused(self):
        with self.assertRaises(ValueError):
            catalog._template({"group": "business", "name_ar": "أ", "name_en": "a",
                               "blocks": ("text",)})

    def test_a_template_in_an_unknown_group_is_refused(self):
        with self.assertRaises(ValueError):
            catalog._template({"id": "x-01", "group": "cooking", "name_ar": "أ",
                               "name_en": "a", "blocks": ("text",)})

    def test_a_template_without_blocks_is_refused(self):
        with self.assertRaises(ValueError):
            catalog._template({"id": "x-01", "group": "business", "name_ar": "أ",
                               "name_en": "a", "blocks": ()})

    def test_a_template_with_an_unknown_block_is_refused(self):
        with self.assertRaises(ValueError):
            catalog._template({"id": "x-01", "group": "business", "name_ar": "أ",
                               "name_en": "a", "blocks": ("video",)})

    def test_a_template_without_a_name_is_refused(self):
        with self.assertRaises(ValueError):
            catalog._template({"id": "x-01", "group": "business", "name_ar": "أ",
                               "name_en": "  ", "blocks": ("text",)})

    def test_a_template_with_no_pages_is_refused(self):
        with self.assertRaises(ValueError):
            catalog._template({"id": "x-01", "group": "business", "name_ar": "أ",
                               "name_en": "a", "blocks": ("text",), "pages": 0})


if __name__ == "__main__":
    unittest.main()
