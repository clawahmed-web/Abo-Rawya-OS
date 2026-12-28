"""A file that changed after its check must not be launched."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from launch_guard import ALLOW, REFUSE, describe, guard_launch

DIGEST = "a" * 64
OTHER = "b" * 64
APPROVED = {"path": "/home/owner/Downloads/setup.exe", "size": 1024, "sha256": DIGEST,
            "mtime": 1000.0}


def current(**changes):
    base = {"present": True, "readable": True, "size": 1024, "sha256": DIGEST,
            "mtime": 1000.0}
    base.update(changes)
    return base


class AllowTests(unittest.TestCase):
    def test_unchanged_file_is_allowed(self):
        result = guard_launch(APPROVED, current())
        self.assertEqual(result["state"], ALLOW)
        self.assertEqual(result["sha256"], DIGEST)

    def test_older_modification_time_is_allowed(self):
        self.assertEqual(guard_launch(APPROVED, current(mtime=900.0))["state"], ALLOW)

    def test_digest_case_does_not_matter(self):
        self.assertEqual(guard_launch(APPROVED, current(sha256=DIGEST.upper()))["state"], ALLOW)

    def test_missing_times_on_both_sides_is_allowed(self):
        approved = dict(APPROVED)
        approved.pop("mtime")
        self.assertEqual(guard_launch(approved, current(mtime=None))["state"], ALLOW)


class RefuseTests(unittest.TestCase):
    def test_missing_file_is_refused(self):
        result = guard_launch(APPROVED, current(present=False))
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("not there", result["reason"])

    def test_unreadable_file_is_refused(self):
        result = guard_launch(APPROVED, current(readable=False))
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("could not be read", result["reason"])

    def test_size_change_is_refused_and_reported(self):
        result = guard_launch(APPROVED, current(size=2048))
        self.assertEqual(result["state"], REFUSE)
        self.assertEqual(result["approved_size"], 1024)
        self.assertEqual(result["current_size"], 2048)

    def test_digest_change_is_refused(self):
        result = guard_launch(APPROVED, current(sha256=OTHER))
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("no longer matches", result["reason"])

    def test_newer_modification_time_is_refused_even_with_same_digest(self):
        result = guard_launch(APPROVED, current(mtime=2000.0))
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("modified", result["reason"])

    def test_approved_record_without_digest_is_refused(self):
        approved = dict(APPROVED)
        approved["sha256"] = None
        result = guard_launch(approved, current())
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("no digest", result["reason"])

    def test_current_record_without_digest_is_refused(self):
        self.assertEqual(guard_launch(APPROVED, current(sha256=None))["state"], REFUSE)

    def test_record_without_a_path_is_not_an_approval(self):
        approved = dict(APPROVED)
        approved["path"] = ""
        result = guard_launch(approved, current())
        self.assertEqual(result["state"], REFUSE)
        self.assertIn("no approval", result["reason"])


class InputTests(unittest.TestCase):
    def test_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            guard_launch(APPROVED, current(size=-1))

    def test_fractional_size_is_refused(self):
        with self.assertRaises(ValueError):
            guard_launch(APPROVED, current(size=10.5))

    def test_short_digest_is_refused(self):
        with self.assertRaises(ValueError):
            guard_launch(APPROVED, current(sha256="abc"))

    def test_non_hex_digest_is_refused(self):
        with self.assertRaises(ValueError):
            guard_launch(APPROVED, current(sha256="z" * 64))

    def test_non_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            guard_launch(None, current())

    def test_text_modification_time_is_refused(self):
        with self.assertRaises(ValueError):
            guard_launch(APPROVED, current(mtime="later"))


class DescribeTests(unittest.TestCase):
    def test_allowed_sentence(self):
        self.assertTrue(describe(guard_launch(APPROVED, current())).startswith("Launch allowed"))

    def test_refused_sentence_carries_the_reason(self):
        sentence = describe(guard_launch(APPROVED, current(sha256=OTHER)))
        self.assertTrue(sentence.startswith("Launch refused"))
        self.assertIn("digest", sentence)

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "maybe"})


if __name__ == "__main__":
    unittest.main()
