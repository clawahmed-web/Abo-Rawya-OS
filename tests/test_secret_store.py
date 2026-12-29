"""Keys are kept by name, shown masked, and only handed to the code that sends them."""
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import secret_store

TOKEN = "cf-token-abcdef123456"


def store(path="/tmp/keys.json"):
    return secret_store.SecretStore(path)


class AddTests(unittest.TestCase):
    def test_a_key_is_kept_and_listed(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare Workers AI")
        self.assertTrue(keys.has("cloudflare"))

    def test_an_empty_key_is_refused(self):
        with self.assertRaises(ValueError):
            store().add("cloudflare", "  ", "Cloudflare")

    def test_an_empty_name_is_refused(self):
        with self.assertRaises(ValueError):
            store().add(" ", TOKEN, "Cloudflare")

    def test_a_name_with_a_space_is_refused(self):
        with self.assertRaises(ValueError):
            store().add("my key", TOKEN, "Cloudflare")

    def test_a_service_is_required(self):
        with self.assertRaises(ValueError):
            store().add("cloudflare", TOKEN, "")

    def test_the_same_name_twice_is_refused(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare")
        with self.assertRaises(ValueError):
            keys.add("cloudflare", "other", "Cloudflare")


class HiddenValueTests(unittest.TestCase):
    def setUp(self):
        self.keys = store()
        self.keys.add("cloudflare", TOKEN, "Cloudflare Workers AI")

    def test_the_listing_never_carries_the_value(self):
        self.assertNotIn(TOKEN, json.dumps(self.keys.names(), ensure_ascii=False))

    def test_the_listing_shows_a_masked_tail(self):
        tail = self.keys.names()[0]["tail"]
        self.assertTrue(tail.endswith(TOKEN[-4:]))
        self.assertNotIn(TOKEN[:-4], tail)

    def test_the_report_never_carries_the_value(self):
        self.assertNotIn(TOKEN, json.dumps(self.keys.report(), ensure_ascii=False))

    def test_a_short_key_is_masked_completely(self):
        self.assertEqual(secret_store.mask("abc"), "***")

    def test_the_value_is_handed_only_through_get(self):
        self.assertEqual(self.keys.get("cloudflare"), TOKEN)

    def test_an_unknown_name_has_no_value(self):
        with self.assertRaises(KeyError):
            self.keys.get("nothing")


class RotateTests(unittest.TestCase):
    def test_rotating_changes_the_value(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare")
        keys.rotate("cloudflare", "new-token-9999")
        self.assertEqual(keys.get("cloudflare"), "new-token-9999")

    def test_rotating_marks_the_date(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare")
        self.assertTrue(keys.rotate("cloudflare", "new-token-9999")["rotated"])

    def test_rotating_something_absent_is_refused(self):
        with self.assertRaises(KeyError):
            store().rotate("nothing", "x")

    def test_removing_a_key_says_it_was_there(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare")
        self.assertTrue(keys.remove("cloudflare"))
        self.assertFalse(keys.has("cloudflare"))

    def test_removing_something_absent_says_so(self):
        self.assertFalse(store().remove("nothing"))


class FileTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "keys.json")

    def test_the_file_is_only_for_the_owner(self):
        keys = secret_store.SecretStore(self.path)
        keys.add("cloudflare", TOKEN, "Cloudflare")
        keys.save()
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)

    def test_what_was_saved_is_read_back(self):
        keys = secret_store.SecretStore(self.path)
        keys.add("cloudflare", TOKEN, "Cloudflare")
        keys.save()
        again = secret_store.SecretStore.load(self.path)
        self.assertEqual(again.get("cloudflare"), TOKEN)

    def test_a_missing_file_starts_empty(self):
        again = secret_store.SecretStore.load(os.path.join(self.folder, "nothing.json"))
        self.assertEqual(again.names(), [])

    def test_a_broken_file_starts_empty(self):
        Path(self.path).write_text("not json", encoding="utf-8")
        self.assertEqual(secret_store.SecretStore.load(self.path).names(), [])


class ReportTests(unittest.TestCase):
    def test_the_report_counts_the_keys(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare")
        keys.add("other", "abc-1234", "Another service")
        self.assertEqual(keys.report()["total"], 2)

    def test_the_report_says_the_protection_is_permissions(self):
        self.assertIn("permissions", store().report()["protection"])

    def test_the_keys_of_one_service_can_be_listed(self):
        keys = store()
        keys.add("cloudflare", TOKEN, "Cloudflare")
        keys.add("other", "abc-1234", "Another service")
        self.assertEqual(len(keys.for_service("Cloudflare")), 1)


if __name__ == "__main__":
    unittest.main()
