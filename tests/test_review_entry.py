import configparser
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "config/includes.chroot/usr/lib/abo-rawya"))
from review_entry import review_argument


class ReviewEntryTests(unittest.TestCase):
    def test_single_local_exe_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "game ; $name.EXE"
            p.write_bytes(b"fixture")
            self.assertEqual(review_argument(["--review-exe", str(p)]), str(p))
            self.assertIsNone(review_argument([]))
            link = Path(d) / "link.exe"
            link.symlink_to(p)
            folder = Path(d) / "folder.exe"
            folder.mkdir()
            for args in (
                [str(p)], ["--review-exe", "relative.exe"],
                ["--review-exe", "https://example.com/game.exe"],
                ["--review-exe", str(link)], ["--review-exe", str(folder)],
                ["--review-exe", str(p), str(p)], ["--review-exe", str(p.with_suffix(".dll"))],
                ["--review-exe", str(p.with_name("missing.exe"))],
            ):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    review_argument(args)

    def test_desktop_registration(self):
        entry = configparser.ConfigParser(interpolation=None)
        entry.read(ROOT / "config/includes.chroot/usr/share/applications/abo-rawya-exe-review.desktop")
        data = entry["Desktop Entry"]
        self.assertEqual(data["Exec"], "/usr/bin/python3 /usr/lib/abo-rawya/runtime_window.py --review-exe %f")
        self.assertEqual(data["Terminal"], "false")
        self.assertIn("application/x-msdownload;", data["MimeType"])
        self.assertIn("application/vnd.microsoft.portable-executable;", data["MimeType"])
