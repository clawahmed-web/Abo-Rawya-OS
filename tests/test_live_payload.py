import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from verify_live_payload import installed_packages,requested_packages,verify,CRITICAL


class LivePayloadTests(unittest.TestCase):
    def test_status_and_package_list(self):
        self.assertEqual(installed_packages("Package: nemo\nStatus: install ok installed\nDescription: test\n more\n\nPackage: dolphin\nStatus: deinstall ok config-files\n"),{"nemo"})
        self.assertEqual(requested_packages("nemo\n# comment\nxdg-utils # comment\n"),{"nemo","xdg-utils"})
        for text in ("","$(cmd)","nemo=1"):
            with self.assertRaises(ValueError):requested_packages(text)

    def test_exact_content_and_missing_packages(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);package_list=root/"config/package-lists/rawya.list.chroot"
            package_list.parent.mkdir(parents=True);package_list.write_text("nemo\ndolphin\n")
            data={"var/lib/dpkg/status":b"Package: nemo\nStatus: install ok installed\n\nPackage: dolphin\nStatus: install ok installed\n"}
            for name in CRITICAL:
                target=root/"config/includes.chroot"/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(name.encode());data[name]=target.read_bytes()
            self.assertEqual(verify(root,data.__getitem__)["requested_installed"],["dolphin","nemo"])
            data[CRITICAL[0]]=b"stale"
            with self.assertRaisesRegex(ValueError,"differs from source"):verify(root,data.__getitem__)
            data["var/lib/dpkg/status"]=b"Package: nemo\nStatus: install ok installed\n"
            with self.assertRaisesRegex(ValueError,"Missing installed packages: dolphin"):verify(root,data.__getitem__)


class TheCriticalListMatchesTheTree(unittest.TestCase):
    """Every file the payload check demands must be one the tree really ships."""

    def test_every_critical_file_exists_in_the_image_tree(self):
        root = Path(__file__).resolve().parents[1]
        for name in CRITICAL:
            with self.subTest(name=name):
                self.assertTrue((root / "config" / "includes.chroot" / name).is_file(),
                                "{} is demanded by the payload check but not in the tree".format(name))

    def test_the_first_start_and_the_installer_are_checked_in_the_payload(self):
        for name in ("usr/lib/abo-rawya/first_boot_launch.py",
                     "usr/lib/abo-rawya/first_boot_gate.py",
                     "etc/xdg/autostart/abo-rawya-first-boot.desktop",
                     "usr/lib/abo-rawya/install_flow.py",
                     "usr/lib/abo-rawya/install_review.py",
                     "usr/lib/abo-rawya/install_window.py",
                     "usr/lib/abo-rawya/install_locale.py"):
            with self.subTest(name=name):
                self.assertIn(name, CRITICAL)

    def test_the_words_and_their_arrows_are_checked_in_the_payload(self):
        # Qt's words live in a module and in two small files the stylesheet points at;
        # an image that carries one and not the others is a dialog in two languages, or
        # a filter box with no arrow.
        for name in ("usr/lib/abo-rawya/qt_texts.py",
                     "usr/lib/abo-rawya/localization.py",
                     "usr/lib/abo-rawya/icons/combo-arrow-on-dark.svg",
                     "usr/lib/abo-rawya/icons/combo-arrow-on-light.svg"):
            with self.subTest(name=name):
                self.assertIn(name, CRITICAL)

    def test_the_list_has_no_duplicates(self):
        self.assertEqual(len(CRITICAL), len(set(CRITICAL)))


class TheListFollowsTheInstaller(unittest.TestCase):
    def test_every_local_module_the_installer_imports_is_checked(self):
        # The list is what proves an image carries the installer. A module the installer
        # imports and the list forgets is a broken image the build calls good - the exact
        # hole this file was written for, one level deeper.
        import re
        from pathlib import Path
        from verify_live_payload import CRITICAL

        lib = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
        listed = set(CRITICAL)
        wanted = ("install_flow", "install_review", "install_review_ui", "install_window",
                  "first_boot_launch", "first_boot_window", "first_boot_gate",
                  "update_at_start", "update_run", "hub", "settings_ui")
        missing = []
        for name in wanted:
            text = (lib / f"{name}.py").read_text(encoding="utf-8")
            for found in re.findall(r"^(?:import|from)\s+([a-z_][a-z0-9_]*)", text, re.M):
                if (lib / f"{found}.py").exists() and f"usr/lib/abo-rawya/{found}.py" not in listed:
                    missing.append(f"{name} imports {found}")
        self.assertEqual(missing, [])
