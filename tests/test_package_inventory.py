import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "config/includes.chroot/usr/lib/abo-rawya"))
from install_profiles import CORE
from package_inventory import ReviewError, installed_packages, review_selection, simulate_packages


def completed(args, stdout="", stderr="", code=0):
    return subprocess.CompletedProcess(args, code, stdout, stderr)


class PackageInventoryTests(unittest.TestCase):
    def test_trusted_status_and_dry_run(self):
        calls = []
        def runner(args, **kwargs):
            calls.append((args, kwargs))
            if args[0].endswith("dpkg-query"):
                return completed(args, "clamav\tinstalled\nlibreoffice\tconfig-files\n"
                                       "firefox-esr\tinstalled\nlibreoffice\tunpacked\n")
            return completed(args, "Inst libreoffice (1 fixture)\nConf libreoffice (1 fixture)\n")
        report = review_selection(["office"], runner)
        self.assertEqual(set(report["already_installed"]), {"clamav", "firefox-esr"})
        self.assertIn("libreoffice", report["missing"])
        self.assertTrue(CORE.issubset(report["requested"]))
        self.assertEqual(report["simulation"]["status"], "simulated")
        self.assertEqual(len(report["simulation"]["changes"]), 2)
        self.assertEqual(calls[0][0][0], "/usr/bin/dpkg-query")
        self.assertEqual(calls[1][0][:4], ["/usr/bin/apt-get", "--simulate", "--no-remove", "install"])
        self.assertEqual(set(calls[1][0][4:]), set(report["missing"]))
        for _, kwargs in calls:
            self.assertNotIn("shell", kwargs)
            self.assertEqual(kwargs["env"]["LC_ALL"], "C")
            self.assertLessEqual(kwargs["timeout"], 30)

    def test_invalid_status_and_query_failure(self):
        for data, code in (("bad record", 0), ("clamav\tmystery\n", 0), ("", 1), ("", 0), ("clamav\tconfig-files\n", 0)):
            with self.subTest(data=data, code=code), self.assertRaises(ReviewError):
                installed_packages(lambda args, **kw: completed(args, data, code=code))

    def test_apt_rejects_removal_and_failure(self):
        for stdout, stderr, code in (("Remv clamav [1]\n", "", 0),
                                      ("Purg clamav [1]\n", "", 0),
                                      ("", "E: Unable to locate package", 100)):
            with self.subTest(stdout=stdout, code=code):
                result = simulate_packages(["clamav"], lambda args, **kw: completed(args, stdout, stderr, code))
                self.assertEqual(result["status"], "blocked")
                self.assertFalse(result["changes"])

    def test_unknown_package_and_empty_selection(self):
        def unexpected(*args, **kwargs):
            self.fail("Unexpected package tool call")
        for packages in (["--help"], ["unknown"], "clamav", [None]):
            with self.assertRaises(ValueError):
                simulate_packages(packages, unexpected)
        self.assertEqual(simulate_packages([], unexpected)["status"], "no-missing")
        with self.assertRaises(ValueError):
            review_selection(["unknown"], unexpected)

    def test_complete_core_and_timeout(self):
        def runner(args, **kw):
            if args[0].endswith("dpkg-query"):
                return completed(args, "".join(name + "\tinstalled\n" for name in CORE))
            self.fail("APT must not run when everything is locally installed")
        self.assertEqual(review_selection([], runner)["simulation"]["status"], "no-missing")
        def timeout(args, **kw):
            raise subprocess.TimeoutExpired(args, kw["timeout"])
        with self.assertRaises(ReviewError):
            installed_packages(timeout)
        def partial(args, **kw):
            if args[0].endswith("dpkg-query"):
                return completed(args, "clamav\tinstalled\n")
            return timeout(args, **kw)
        result = review_selection([], partial)
        self.assertEqual(result["already_installed"], ("clamav",))
        self.assertEqual(result["simulation"]["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
