"""Where the fault is, and never a guess about where it is."""
import sys
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
import fault_locator as locator

GIB = 1024 ** 3


def snapshot(services=(), packages=(), mounts=None, boot="clean"):
    return {
        "services": {"state": "ok", "reason": "", "items": [{"name": n, "load": "loaded"} for n in services]},
        "packages": {"state": "ok", "reason": "", "items": list(packages)},
        "boot": {"state": "ok", "reason": "", "boot": boot},
        "disks": {"state": "ok", "reason": "", "mounts": mounts if mounts is not None else
                  [{"mount": "/", "free_bytes": 50 * GIB, "low": False}], "low": []},
        "unknown": [],
        "complete": True,
        "recovered": [],
    }


def fault(component):
    return {"kind": "fault", "component": component, "reason": "عطل في " + component}


class ServiceTests(unittest.TestCase):
    def test_a_failed_unit_is_located_as_a_service(self):
        self.assertEqual(locator.locate(fault("engine.service"), snapshot(services=["engine.service"]))["kind"],
                         locator.SERVICE)

    def test_the_service_name_is_kept(self):
        place = locator.locate(fault("engine.service"), snapshot(services=["engine.service"]))
        self.assertEqual(place["component"], "engine.service")

    def test_a_service_without_an_evidenced_path_gets_the_unit_convention(self):
        place = locator.locate(fault("engine.service"), snapshot(services=["engine.service"]))
        self.assertEqual(place["where"], "/usr/lib/systemd/system/engine.service")

    def test_a_convention_path_is_marked_as_a_convention(self):
        place = locator.locate(fault("engine.service"), snapshot(services=["engine.service"]))
        self.assertEqual(place["path_source"], "convention")

    def test_a_bare_unit_name_gets_the_service_suffix_once(self):
        place = locator.locate(fault("engine"), snapshot(services=["engine"]))
        self.assertEqual(place["where"], "/usr/lib/systemd/system/engine.service")

    def test_an_evidenced_path_beats_the_convention(self):
        place = locator.locate(fault("engine.service"), snapshot(services=["engine.service"]),
                               evidence={"paths": {"engine.service": "/etc/systemd/system/engine.service"}})
        self.assertEqual(place["where"], "/etc/systemd/system/engine.service")

    def test_an_evidenced_path_is_marked_as_evidence(self):
        place = locator.locate(fault("engine.service"), snapshot(services=["engine.service"]),
                               evidence={"paths": {"engine.service": "/etc/systemd/system/engine.service"}})
        self.assertEqual(place["path_source"], "evidence")

    def test_a_located_service_is_located(self):
        self.assertTrue(locator.locate(fault("engine.service"), snapshot(services=["engine.service"]))["located"])

    def test_the_service_reason_names_the_place(self):
        place = locator.locate(fault("engine.service"), snapshot(services=["engine.service"]))
        self.assertIn("خدمة", place["reason"])
        self.assertIn("engine.service", place["reason"])


class PackageTests(unittest.TestCase):
    def test_a_broken_package_is_located_as_a_package(self):
        self.assertEqual(locator.locate(fault("openssl"), snapshot(packages=["openssl"]))["kind"], locator.PACKAGE)

    def test_a_package_gets_no_invented_path(self):
        place = locator.locate(fault("openssl"), snapshot(packages=["openssl"]))
        self.assertIsNone(place["where"])

    def test_a_package_without_a_path_has_no_path_source(self):
        place = locator.locate(fault("openssl"), snapshot(packages=["openssl"]))
        self.assertIsNone(place["path_source"])

    def test_the_package_reason_names_the_package(self):
        place = locator.locate(fault("openssl"), snapshot(packages=["openssl"]))
        self.assertIn("حزمة", place["reason"])
        self.assertIn("openssl", place["reason"])

    def test_a_package_dependency_list_is_carried(self):
        place = locator.locate(fault("openssl"), snapshot(packages=["openssl"]),
                               evidence={"dependencies": {"openssl": ["libc6"]}})
        self.assertEqual(place["related"], ["libc6"])


class MountTests(unittest.TestCase):
    def test_a_low_disk_is_located_as_a_mount(self):
        place = locator.locate(fault("/home"), snapshot(mounts=[{"mount": "/home", "free_bytes": 1 * GIB}]))
        self.assertEqual(place["kind"], locator.MOUNT)

    def test_the_mount_keeps_its_path(self):
        place = locator.locate(fault("/home"), snapshot(mounts=[{"mount": "/home", "free_bytes": 1 * GIB}]))
        self.assertEqual(place["where"], "/home")

    def test_a_mount_reason_says_disk(self):
        place = locator.locate(fault("/home"), snapshot(mounts=[{"mount": "/home", "free_bytes": 1 * GIB}]))
        self.assertIn("قرص", place["reason"])


class BootTests(unittest.TestCase):
    def test_a_failed_boot_is_located_as_the_boot(self):
        place = locator.locate(fault("boot"), snapshot(boot="failed"))
        self.assertEqual(place["kind"], locator.BOOT)

    def test_the_boot_reason_says_boot(self):
        place = locator.locate(fault("boot"), snapshot(boot="failed"))
        self.assertIn("الإقلاع", place["reason"])

    def test_an_unread_boot_source_is_not_located(self):
        snap = snapshot(boot="failed")
        snap["boot"]["state"] = "unknown"
        self.assertNotEqual(locator.locate(fault("boot"), snap)["kind"], locator.BOOT)


class UnknownTests(unittest.TestCase):
    def test_an_unmatched_name_is_unknown(self):
        self.assertEqual(locator.locate(fault("ghost.service"), snapshot(services=["engine.service"]))["kind"],
                         locator.UNKNOWN)

    def test_an_unknown_place_says_it_does_not_know(self):
        place = locator.locate(fault("ghost.service"), snapshot(services=["engine.service"]))
        self.assertIn("مش معروف", place["reason"])

    def test_an_unknown_place_is_not_located(self):
        self.assertFalse(locator.locate(fault("ghost.service"), snapshot())["located"])

    def test_a_finding_without_a_component_is_unknown(self):
        self.assertEqual(locator.locate({"kind": "fault", "reason": "؟"})["kind"], locator.UNKNOWN)

    def test_a_finding_that_is_not_a_dict_is_refused(self):
        with self.assertRaises(ValueError):
            locator.locate("engine.service")

    def test_bad_evidence_is_refused(self):
        with self.assertRaises(ValueError):
            locator.locate(fault("engine.service"), evidence="units")

    def test_a_path_for_another_name_does_not_place_this_one(self):
        place = locator.locate(fault("ghost.service"), snapshot(),
                               evidence={"paths": {"engine.service": "/x"}})
        self.assertIsNone(place["where"])


class AmbiguousTests(unittest.TestCase):
    def test_a_name_in_two_kinds_is_ambiguous(self):
        place = locator.locate(fault("docker"), snapshot(services=["docker"], packages=["docker"]))
        self.assertEqual(place["kind"], locator.AMBIGUOUS)

    def test_an_ambiguous_place_keeps_both_candidates(self):
        place = locator.locate(fault("docker"), snapshot(services=["docker"], packages=["docker"]))
        self.assertEqual(len(place["candidates"]), 2)

    def test_an_ambiguous_place_does_not_pick_one(self):
        place = locator.locate(fault("docker"), snapshot(services=["docker"], packages=["docker"]))
        self.assertIsNone(place["where"])

    def test_an_ambiguous_place_is_not_located(self):
        self.assertFalse(locator.locate(fault("docker"), snapshot(services=["docker"], packages=["docker"]))["located"])

    def test_the_ambiguous_reason_says_so(self):
        place = locator.locate(fault("docker"), snapshot(services=["docker"], packages=["docker"]))
        self.assertIn("أكتر من حاجة", place["reason"])


class ReportTests(unittest.TestCase):
    def report(self):
        return {"verdict": "fault", "faults": [fault("engine.service"), fault("openssl")],
                "noise": [], "gaps": [], "line": "فيه عطل."}

    def test_locate_all_returns_one_place_per_fault(self):
        self.assertEqual(len(locator.locate_all(self.report(), snapshot(services=["engine.service"],
                                                                       packages=["openssl"]))["locations"]), 2)

    def test_locate_all_ignores_noise(self):
        report = self.report()
        report["noise"] = [{"kind": "noise", "component": "x.service", "reason": "رجعت"}]
        answer = locator.locate_all(report, snapshot(services=["engine.service"], packages=["openssl"]))
        self.assertEqual(len(answer["locations"]), 2)

    def test_locate_all_separates_the_unplaced(self):
        answer = locator.locate_all({"faults": [fault("engine.service"), fault("ghost")]},
                                    snapshot(services=["engine.service"]))
        self.assertEqual(len(answer["placed"]), 1)
        self.assertEqual(len(answer["unplaced"]), 1)

    def test_locate_all_keeps_the_unread_sources(self):
        answer = locator.locate_all({"faults": [], "gaps": ["الخدمات مش مقروءة"]})
        self.assertEqual(answer["unread"], ["الخدمات مش مقروءة"])

    def test_a_report_with_no_faults_has_no_places(self):
        self.assertEqual(locator.locate_all({"faults": []})["locations"], [])

    def test_a_quiet_report_line_says_nothing_to_locate(self):
        self.assertIn("مفيش عَرَض", locator.locate_all({"faults": []})["line"])

    def test_a_fully_placed_report_says_so(self):
        answer = locator.locate_all({"faults": [fault("engine.service")]}, snapshot(services=["engine.service"]))
        self.assertIn("اتحدد", answer["line"])

    def test_a_partly_placed_report_says_how_many(self):
        answer = locator.locate_all({"faults": [fault("engine.service"), fault("ghost")]},
                                    snapshot(services=["engine.service"]))
        self.assertIn("من 2", answer["line"])

    def test_a_report_of_only_unknowns_says_so(self):
        answer = locator.locate_all({"faults": [fault("ghost")]})
        self.assertIn("مش معروف", answer["line"])


class SafetyTests(unittest.TestCase):
    def test_every_kind_has_a_next_step(self):
        for kind in locator.KINDS:
            self.assertTrue(locator._step(kind, "x"))

    def test_no_next_step_repairs_or_installs_or_restarts(self):
        for kind in locator.KINDS:
            step = locator._step(kind, "x")
            for word in ("rm ", "apt-get install", "dpkg --configure", "systemctl restart", "systemctl stop"):
                self.assertNotIn(word, step)

    def test_the_module_runs_nothing(self):
        source = (LIB / "fault_locator.py").read_text(encoding="utf-8")
        for name in ("subprocess", "import os", "import socket", "systemctl restart"):
            self.assertNotIn(name, source)

    def test_the_module_is_pure(self):
        snap = snapshot(services=["engine.service"])
        first = locator.locate(fault("engine.service"), snap)
        second = locator.locate(fault("engine.service"), snap)
        self.assertEqual(first, second)

    def test_the_snapshot_is_not_changed(self):
        snap = snapshot(services=["engine.service"])
        before = repr(snap)
        locator.locate(fault("engine.service"), snap)
        self.assertEqual(repr(snap), before)

    def test_is_located_is_false_for_junk(self):
        self.assertFalse(locator.is_located(None))
        self.assertFalse(locator.is_located({}))

    def test_the_unit_directory_is_the_system_one(self):
        self.assertEqual(locator.UNIT_DIR, "/usr/lib/systemd/system")

    def test_the_kinds_are_declared(self):
        self.assertEqual(locator.KINDS, ("service", "package", "mount", "boot", "unknown", "ambiguous"))


if __name__ == "__main__":
    unittest.main()
