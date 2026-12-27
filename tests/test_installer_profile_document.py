import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
import install_profiles
from installer_profile_document import (build_document, describe, parse_document, resolve, to_json,
                                       validate_document)


class BuildDocumentTests(unittest.TestCase):
    def test_builds_a_valid_document_and_orders_the_selection(self):
        document = build_document("Ahmed laptop", ["development", "office"], created_at=1765000000)
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["selection"], ["office", "development"])
        self.assertEqual(document["language"], "en")

    def test_arabic_language_is_allowed(self):
        self.assertEqual(build_document("جهاز أحمد", ["office"], language="ar")["language"], "ar")

    def test_rejects_bad_names(self):
        for name in ("", "   ", "a" * 61, "line\nbreak", "tab\there", 5, None):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    build_document(name, ["office"])

    def test_rejects_unknown_language_and_unknown_profile(self):
        with self.assertRaises(ValueError):
            build_document("x", ["office"], language="fr")
        with self.assertRaises(ValueError):
            build_document("x", ["not-a-profile"])

    def test_rejects_duplicate_and_oversized_selections(self):
        with self.assertRaises(ValueError):
            build_document("x", ["office", "office"])
        with self.assertRaises(ValueError):
            build_document("x", list(install_profiles.PROFILES) * 2)

    def test_empty_selection_is_core_only_and_allowed(self):
        document = build_document("core", [])
        self.assertEqual(document["selection"], [])


class ValidateAndJsonTests(unittest.TestCase):
    def test_round_trip_through_json(self):
        document = build_document("Work", ["office"], language="ar", created_at=1765000000)
        restored = parse_document(to_json(document))
        self.assertEqual(restored, document)

    def test_rejects_wrong_schema_version(self):
        document = build_document("Work", ["office"])
        document["schema_version"] = 2
        with self.assertRaises(ValueError):
            validate_document(document)

    def test_rejects_missing_and_wrongly_typed_fields(self):
        good = build_document("Work", ["office"], created_at=5)
        for field, value in (
            ("name", 5),
            ("language", "de"),
            ("selection", "office"),
            ("selection", ["office", "office"]),
            ("created_at", -1),
            ("created_at", True),
        ):
            with self.subTest(field=field, value=value):
                broken = dict(good)
                broken[field] = value
                with self.assertRaises(ValueError):
                    validate_document(broken)
        missing = dict(good)
        del missing["name"]
        with self.assertRaises(ValueError):
            validate_document(missing)

    def test_rejects_broken_or_oversized_json(self):
        with self.assertRaises(ValueError):
            parse_document(b"{not json")
        with self.assertRaises(ValueError):
            parse_document(b"")
        with self.assertRaises(ValueError):
            parse_document(json.dumps(build_document("Work", ["office"])).encode(), max_bytes=8)
        with self.assertRaises(ValueError):
            parse_document(b'{"schema_version": 1, "schema_version": 1}')
        with self.assertRaises(ValueError):
            parse_document(5)

    def test_names_are_trimmed_not_truncated(self):
        self.assertEqual(build_document("  Work  ", ["office"])["name"], "Work")


class ResolveTests(unittest.TestCase):
    def test_resolution_matches_the_planner(self):
        document = build_document("Work", ["office", "development"])
        resolved = resolve(document, installed=("git", "not-installed"))
        planned = install_profiles.plan(["office", "development"], ("git", "not-installed"))
        for key in ("profiles", "core", "requested", "already_installed", "missing", "external_requirements"):
            self.assertEqual(resolved[key], planned[key], key)
        self.assertEqual(resolved["name"], "Work")

    def test_core_is_always_present_and_external_requirements_surface(self):
        resolved = resolve(build_document("Office", ["office"]))
        self.assertIn("task-kde-desktop", resolved["requested"])
        self.assertTrue(any("Microsoft Office" in item for item in resolved["external_requirements"]))

    def test_core_only_document_resolves_to_core(self):
        resolved = resolve(build_document("Core", []))
        self.assertEqual(set(resolved["requested"]), set(install_profiles.CORE))
        self.assertEqual(resolved["external_requirements"], ())

    def test_resolve_rejects_an_invalid_document(self):
        with self.assertRaises(ValueError):
            resolve({"schema_version": 99})


class DescribeTests(unittest.TestCase):
    def test_describes_core_only_and_selected(self):
        self.assertIn("core only", describe(build_document("Core", [])))
        sentence = describe(build_document("Work", ["office", "development"]))
        self.assertIn("2 optional profile(s)", sentence)
        self.assertIn("Office", sentence)

    def test_describe_rejects_invalid_input(self):
        with self.assertRaises(ValueError):
            describe({"schema_version": 1})


if __name__ == "__main__":
    unittest.main()
