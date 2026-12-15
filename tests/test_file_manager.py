import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from file_manager import available, set_default, MANAGERS, launch_plan
from preferences import load, save, validate


class FileManagerTests(unittest.TestCase):
    def test_verified_default_and_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for desktop in MANAGERS.values():
                (root/desktop).write_text("[Desktop Entry]\n")
            calls=[]
            def finder(name):return "/usr/bin/"+name
            def runner(args,**kwargs):
                calls.append(args)
                return subprocess.CompletedProcess(args,0,"nemo.desktop\n" if args[1]=="query" else "","")
            with patch("file_manager.os.geteuid",return_value=1000):
                self.assertEqual(set_default("nemo",finder=finder,runner=runner,applications=root),"nemo")
                self.assertEqual(calls,[["/usr/bin/xdg-mime","default","nemo.desktop","inode/directory"],["/usr/bin/xdg-mime","query","default","inode/directory"]])
                with self.assertRaises(ValueError):set_default("dolphin",finder=finder,runner=runner,applications=root)
                with self.assertRaises(ValueError):set_default("invalid",finder=finder,runner=runner,applications=root)
                with self.assertRaises(ValueError):set_default("nemo",finder=lambda _:None,runner=runner,applications=root)
            with patch("file_manager.os.geteuid",return_value=0):
                with self.assertRaises(ValueError):set_default("nemo",finder=finder,runner=runner,applications=root)

    def test_preferences_preserve_other_settings(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"preferences.json"
            save({"file_manager":"nemo","mascot_size":120},p)
            self.assertEqual(load(p)["file_manager"],"nemo")
            self.assertEqual(load(p)["mascot_size"],120)
            self.assertEqual(validate({"file_manager":"malicious"})["file_manager"],"dolphin")
            self.assertFalse(available("unknown"))

    def test_launch_plan_no_desktop_and_local_paths(self):
        self.assertEqual(launch_plan("dolphin"),("dolphin",()))
        self.assertEqual(launch_plan("nemo"),("nemo",("--no-desktop",)))
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/"folder ; name";folder.mkdir()
            self.assertEqual(launch_plan("nemo",folder),("nemo",("--no-desktop",str(folder))))
            for manager, target in (("invalid",folder),("nemo","relative"),("dolphin",folder/"missing")):
                with self.subTest(manager=manager,target=target),self.assertRaises(ValueError):
                    launch_plan(manager,target)
