"""A wrong message becomes three things: what happened, why, and the way back."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import error_guide as guide


def report(**kwargs):
    base = {"text": "", "path": "", "code": None, "program": ""}
    base.update(kwargs)
    return base


def steps_of(answer):
    return " ".join(answer["steps"])


class ProtectionTests(unittest.TestCase):
    def answer(self):
        return guide.explain(report(text="Defender: threat removed, file quarantined",
                                    path="C:/Games/game/core.dll"))

    def test_it_is_known(self):
        self.assertEqual(self.answer()["id"], "protection_removed")

    def test_it_says_the_file_was_removed(self):
        self.assertIn("شال", self.answer()["what"])

    def test_it_names_the_original_place(self):
        self.assertIn("C:/Games/game/core.dll", self.answer()["what"])

    def test_it_points_at_the_quarantine(self):
        self.assertIn("الحجر", steps_of(self.answer()))

    def test_it_says_the_installer_brings_the_file_back(self):
        self.assertIn("installer", steps_of(self.answer()))

    def test_it_names_the_system_repair_commands(self):
        self.assertIn("sfc /scannow", steps_of(self.answer()))

    def test_it_names_the_image_repair(self):
        self.assertIn("DISM", steps_of(self.answer()))

    def test_it_forbids_download_sites(self):
        self.assertIn(guide.NEVER_FROM_DOWNLOAD_SITES, steps_of(self.answer()))

    def test_the_arabic_wording_matches_too(self):
        self.assertEqual(guide.explain(report(text="الملف اتشال من برنامج الحماية"))["id"],
                         "protection_removed")


class DllTests(unittest.TestCase):
    def answer(self, name="vcruntime140.dll"):
        return guide.explain(report(text="{} was not found".format(name),
                                    program="game.exe"))

    def test_it_is_known(self):
        self.assertEqual(self.answer()["id"], "missing_dll")

    def test_it_names_the_file(self):
        self.assertIn("vcruntime140.dll", self.answer()["what"])

    def test_it_names_the_official_package(self):
        self.assertIn("Visual C++", steps_of(self.answer()))

    def test_it_names_the_vendor(self):
        self.assertIn("Microsoft", steps_of(self.answer()))

    def test_it_says_where_to_get_it(self):
        self.assertIn("الحزمة الرسمية", steps_of(self.answer()))

    def test_it_forbids_download_sites(self):
        self.assertIn(guide.NEVER_FROM_DOWNLOAD_SITES, steps_of(self.answer()))

    def test_a_file_outside_the_catalogue_still_gets_a_way_forward(self):
        answer = self.answer("weird_thing.dll")
        self.assertEqual(answer["id"], "missing_dll")
        self.assertTrue(answer["steps"])

    def test_a_file_outside_the_catalogue_does_not_invent_a_package(self):
        self.assertNotIn("Microsoft Visual", steps_of(self.answer("weird_thing.dll")))

    def test_an_arabic_message_matches(self):
        self.assertEqual(guide.explain(report(text="ملف dll ناقص"))["id"], "missing_dll")

    def test_the_source_is_named_for_a_known_file(self):
        self.assertIn("Microsoft", self.answer()["source"])


class PermissionTests(unittest.TestCase):
    def test_an_errno_of_thirteen_is_a_permission_problem(self):
        self.assertEqual(guide.explain(report(code=13))["id"], "permission_denied")

    def test_a_windows_five_is_a_permission_problem(self):
        self.assertEqual(guide.explain(report(code=5))["id"], "permission_denied")

    def test_the_wording_matches(self):
        self.assertEqual(guide.explain(report(text="Permission denied"))["id"],
                         "permission_denied")

    def test_the_arabic_wording_matches(self):
        self.assertEqual(guide.explain(report(text="صلاحية مرفوضة"))["id"], "permission_denied")

    def test_it_says_to_run_as_administrator(self):
        self.assertIn("مسؤول", steps_of(guide.explain(report(code=13))))

    def test_the_place_is_named(self):
        self.assertIn("C:/Windows", guide.explain(report(code=13, path="C:/Windows/x.ini"))["what"])


class PathTests(unittest.TestCase):
    def test_an_errno_of_two_is_a_missing_path(self):
        self.assertEqual(guide.explain(report(code=2))["id"], "missing_path")

    def test_the_wording_matches(self):
        self.assertEqual(guide.explain(report(text="No such file or directory"))["id"],
                         "missing_path")

    def test_it_mentions_the_drive_letter(self):
        self.assertIn("الحرف", steps_of(guide.explain(report(code=2))))

    def test_it_mentions_a_removable_drive(self):
        self.assertIn("فلاشة", steps_of(guide.explain(report(code=2))))


class VersionTests(unittest.TestCase):
    def test_the_bad_image_code_is_a_version_problem(self):
        self.assertEqual(guide.explain(report(text="0xc000007b"))["id"], "wrong_version")

    def test_it_explains_thirty_two_against_sixty_four(self):
        self.assertIn("32", steps_of(guide.explain(report(text="0xc000007b"))))

    def test_it_points_at_the_graphics_driver(self):
        self.assertIn("تعريف", steps_of(guide.explain(report(text="0xc000007b"))))


class UnknownTests(unittest.TestCase):
    def answer(self):
        return guide.explain(report(text="something odd happened"))

    def test_it_is_not_known(self):
        self.assertFalse(self.answer()["known"])

    def test_it_says_it_does_not_know(self):
        self.assertEqual(self.answer()["what"], guide.NO_IDEA)

    def test_the_paragraph_starts_with_the_honest_line(self):
        self.assertTrue(self.answer()["text"].startswith(guide.NO_IDEA))

    def test_it_offers_a_safe_next_step(self):
        self.assertIn("صورة من الرسالة", steps_of(self.answer()))

    def test_it_never_invents_a_repair_command(self):
        self.assertNotIn("sfc", steps_of(self.answer()))

    def test_it_never_invents_a_file_name(self):
        self.assertNotIn(".dll", steps_of(self.answer()))

    def test_it_forbids_download_sites(self):
        self.assertIn(guide.NEVER_FROM_DOWNLOAD_SITES, steps_of(self.answer()))

    def test_a_dll_mention_is_answered_as_a_dll_problem_not_a_guess(self):
        self.assertEqual(guide.explain(report(text="weird.dll failed"))["id"], "missing_dll")

    def test_a_bare_code_says_it_will_not_guess(self):
        self.assertIn("مش هخمّن", guide.explain(report(code=9999, text="boom"))["cause"])

    def test_a_path_without_a_reason_becomes_the_nearest_guess(self):
        self.assertIn("المسار", guide.explain(report(path="D:/x"))["cause"])


class SourceTests(unittest.TestCase):
    def test_a_vendor_page_is_accepted(self):
        self.assertTrue(guide.official_only("من https://www.microsoft.com/en-us/download"))

    def test_a_random_download_site_is_refused(self):
        self.assertFalse(guide.official_only("من https://dll-files.example/download"))

    def test_a_download_site_that_copies_a_vendor_name_is_refused(self):
        self.assertFalse(guide.official_only("https://microsoft.com.free-dlls.example/x"))

    def test_every_known_answer_points_only_at_official_pages(self):
        cases = [report(text="threat removed, file quarantined", path="C:/a.dll"),
                 report(text="vcruntime140.dll was not found"),
                 report(code=13), report(code=2), report(text="0xc000007b")]
        for case in cases:
            for line in guide.explain(case)["steps"]:
                self.assertTrue(guide.official_only(line))

    def test_the_known_file_has_an_official_source(self):
        self.assertEqual(guide.dll_source("vcruntime140.dll")["vendor"], "Microsoft")

    def test_the_name_is_matched_regardless_of_case(self):
        self.assertIsNotNone(guide.dll_source("VCRUNTIME140.DLL"))

    def test_a_file_outside_the_catalogue_has_no_source(self):
        self.assertIsNone(guide.dll_source("nothing.dll"))

    def test_the_source_name_has_to_be_text(self):
        with self.assertRaises(ValueError):
            guide.dll_source(5)


class ShapeTests(unittest.TestCase):
    def test_every_known_answer_has_a_title(self):
        for item in guide.catalogue():
            self.assertTrue(item["title"])

    def test_the_catalogue_lists_the_five_known_errors(self):
        self.assertEqual([item["id"] for item in guide.catalogue()], list(guide.KNOWN))

    def test_every_answer_has_steps(self):
        for case in (report(text="threat removed", path="C:/a.dll"), report(text="x.dll missing"),
                     report(code=13), report(code=2), report(text="0xc000007b"),
                     report(text="nothing matches")):
            self.assertTrue(guide.explain(case)["steps"])

    def test_the_paragraph_carries_the_three_parts(self):
        text = guide.explain(report(code=13))["text"]
        self.assertIn("اللي حصل", text)
        self.assertIn("السبب", text)
        self.assertIn("الحل", text)

    def test_the_steps_are_numbered_in_the_paragraph(self):
        self.assertIn("1)", guide.explain(report(code=2))["text"])

    def test_a_report_that_is_not_details_is_refused(self):
        with self.assertRaises(ValueError):
            guide.explain("permission denied")

    def test_text_that_is_not_text_is_refused(self):
        with self.assertRaises(ValueError):
            guide.explain({"text": 5})

    def test_a_code_that_is_not_a_number_or_text_is_refused(self):
        with self.assertRaises(ValueError):
            guide.explain({"text": "x", "code": [13]})

    def test_an_answer_that_is_not_known_is_refused_by_describe(self):
        with self.assertRaises(ValueError):
            guide.describe({"id": "maybe"})

    def test_the_module_carries_no_network_code(self):
        source = (LIB / "error_guide.py").read_text(encoding="utf-8")
        for word in ("import socket", "import urllib", "import requests", "http.client", "urlopen"):
            self.assertNotIn(word, source)


if __name__ == "__main__":
    unittest.main()
