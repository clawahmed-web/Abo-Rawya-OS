"""The inspector must show what a file is and never skip the confirmation."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
from runtime_inspector import (ATTENTION, OK, UNKNOWN, describe, inspect)

DIGEST = "d" * 64


def facts(**changes):
    base = {"path": "/home/owner/Downloads/setup.exe", "size": 4096, "sha256": DIGEST,
            "kind": "pe", "arch": "x86_64", "signed": True}
    base.update(changes)
    return base


class IdentifyTests(unittest.TestCase):
    def test_a_signed_windows_program_is_offered_wine(self):
        record = inspect(facts())
        self.assertEqual(record["state"], OK)
        self.assertEqual(record["route"]["name"], "wine")
        self.assertIn("signed", record["route"]["reason"])

    def test_an_unsigned_windows_program_is_offered_the_vm_first(self):
        record = inspect(facts(signed=False))
        self.assertEqual(record["route"]["name"], "vm")
        self.assertEqual(record["state"], ATTENTION)
        self.assertIn("not signed", record["reasons"][0])

    def test_a_windows_program_with_no_signature_check_is_treated_as_unsigned(self):
        record = inspect(facts(signed=None))
        self.assertEqual(record["route"]["name"], "vm")

    def test_an_appimage_runs_natively_and_says_it_is_unsigned(self):
        record = inspect(facts(kind="appimage", signed=None, path="/home/owner/App.AppImage"))
        self.assertEqual(record["route"]["name"], "native")
        self.assertEqual(record["state"], ATTENTION)

    def test_a_debian_package_goes_to_the_package_manager(self):
        record = inspect(facts(kind="deb", path="/home/owner/app.deb"))
        self.assertEqual(record["route"]["name"], "native")
        self.assertIn("package manager", record["route"]["reason"])

    def test_a_linux_program_runs_natively(self):
        record = inspect(facts(kind="elf", path="/home/owner/app"))
        self.assertEqual(record["state"], OK)
        self.assertEqual(record["route"]["name"], "native")

    def test_an_unidentified_file_is_sent_to_inspection(self):
        record = inspect(facts(kind="unknown"))
        self.assertEqual(record["state"], UNKNOWN)
        self.assertEqual(record["route"]["name"], "inspect")


class FieldTests(unittest.TestCase):
    def test_the_record_always_carries_kind_size_and_digest(self):
        fields = {item["name"]: item["value"] for item in inspect(facts())["fields"]}
        self.assertEqual(fields["kind"], "pe")
        self.assertEqual(fields["size"], "4096")
        self.assertEqual(fields["sha256"], DIGEST)

    def test_the_architecture_is_shown_when_known(self):
        fields = {item["name"]: item["value"] for item in inspect(facts())["fields"]}
        self.assertEqual(fields["architecture"], "x86_64")

    def test_the_signature_state_is_always_shown(self):
        for signed, expected in ((True, "signed"), (False, "unsigned"), (None, "not verified")):
            fields = {item["name"]: item["value"]
                      for item in inspect(facts(signed=signed))["fields"]}
            self.assertEqual(fields["signature"], expected)


class ConfirmationTests(unittest.TestCase):
    def test_every_route_needs_confirmation(self):
        for kind in ("pe", "elf", "appimage", "deb", "unknown"):
            self.assertTrue(inspect(facts(kind=kind))["needs_confirmation"])

    def test_no_route_skips_confirmation_even_when_signed(self):
        self.assertTrue(inspect(facts(signed=True))["needs_confirmation"])


class InputTests(unittest.TestCase):
    def test_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            inspect(facts(kind="exe"))

    def test_negative_size_is_refused(self):
        with self.assertRaises(ValueError):
            inspect(facts(size=-1))

    def test_short_digest_is_refused(self):
        with self.assertRaises(ValueError):
            inspect(facts(sha256="abc"))

    def test_empty_path_is_refused(self):
        with self.assertRaises(ValueError):
            inspect(facts(path="  "))

    def test_non_mapping_is_refused(self):
        with self.assertRaises(ValueError):
            inspect(None)


class DescribeTests(unittest.TestCase):
    def test_identified_sentence_names_the_route_and_reason(self):
        sentence = describe(inspect(facts()))
        self.assertIn("wine", sentence)
        self.assertIn("signed", sentence)

    def test_warning_sentence(self):
        self.assertTrue(describe(inspect(facts(signed=False))).startswith("Identified with"))

    def test_foreign_object_is_refused(self):
        with self.assertRaises(ValueError):
            describe({"state": "sure"})


if __name__ == "__main__":
    unittest.main()
