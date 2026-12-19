import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0,str(ROOT))
from package_estimates import parse_package_stanzas, estimate


class PackageEstimateTests(unittest.TestCase):
    def test_parse_valid_metadata_and_kib_conversion(self):
        parsed=parse_package_stanzas(
            "Package: alpha\nSize: 2048\nInstalled-Size: 12\n\n"
            "Package: beta\nSize: 4096\nInstalled-Size: 30\n"
        )
        self.assertEqual(parsed["alpha"],{"download_bytes":2048,"installed_bytes":12*1024})
        self.assertEqual(parsed["beta"]["download_bytes"],4096)

    def test_rejects_invalid_or_missing_metadata(self):
        parsed=parse_package_stanzas(
            "Package: bad/name\nSize: 1\nInstalled-Size: 1\n\n"
            "Package: incomplete\nSize: nope\nInstalled-Size: 2\n\n"
            "Package: negative\nSize: -1\nInstalled-Size: 2\n"
        )
        self.assertEqual(parsed,{})

    def test_partial_estimate_does_not_treat_unknown_as_zero(self):
        def show(package):
            if package=="task-kde-desktop":
                return "Package: task-kde-desktop\nSize: 1000\nInstalled-Size: 2\n"
            return ""
        result=estimate([],show=show)
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["download_bytes"],1000)
        self.assertEqual(result["additional_installed_bytes"],2048)
        self.assertIn("live-boot",result["unknown_packages"])
        self.assertGreater(result["missing_count"],result["estimated_count"])

    def test_complete_estimate_sums_only_missing_packages(self):
        result=estimate([],installed=["task-kde-desktop"],show=lambda package:
            "Package: %s\nSize: 10\nInstalled-Size: 1\n"%package)
        self.assertEqual(result["status"],"complete")
        self.assertEqual(result["download_bytes"],(len(result["packages"]))*10)
        self.assertEqual(result["additional_installed_bytes"],len(result["packages"])*1024)
        self.assertNotIn("task-kde-desktop",result["packages"])

    def test_package_limit_and_bad_selection(self):
        with self.assertRaises(ValueError):
            estimate(["not-a-profile"],show=lambda package:"")
        with self.assertRaises(ValueError):
            estimate([],show=lambda package:"",installed=[])

    def test_estimate_discloses_dependency_and_offline_limits(self):
        result=estimate([],show=lambda package:"")
        self.assertTrue(any("Dependency closure" in item for item in result["limitations"]))
        self.assertTrue(any("Offline" in item for item in result["limitations"]))


if __name__=="__main__":
    unittest.main()
