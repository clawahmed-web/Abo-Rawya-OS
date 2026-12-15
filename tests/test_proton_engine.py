import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from proton_engine import proton_plan,proton_environment,review_proton


class ProtonTests(unittest.TestCase):
    def test_installed_engine_and_real_argument_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            proton=root/"Proton version";proton.mkdir()
            (proton/"toolmanifest.vdf").write_text("fixture")
            (proton/"proton").write_text("#!/bin/sh\nexit 0\n")
            (proton/"proton").chmod(0o700)
            launcher=root/"umu-run"
            launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$1" "$PROTONPATH" "$WINEPREFIX" "$GAMEID" "$PROTONFIXES_DISABLE" "$UMU_RUNTIME_UPDATE"\n')
            launcher.chmod(0o700)
            game=root/"game ; name.exe";game.write_bytes(b"fixture")
            finder=lambda name: str(launcher) if name=="umu-run" else None
            plan=proton_plan(game,proton,finder=finder)
            env=proton_environment(game,proton,{"PATH":"/usr/bin:/bin","UMU_NO_PROTON":"1","LD_PRELOAD":"invalid","PROTONPATH":"wrong","GAMEID":"wrong","HOME":str(root)},finder=finder,data_root=root/"prefixes")
            self.assertNotIn("UMU_NO_PROTON",env)
            self.assertNotIn("LD_PRELOAD",env)
            self.assertEqual(env["GAMEID"],"umu-default")
            self.assertEqual(env["PROTON_VERB"],"waitforexitandrun")
            self.assertTrue(Path(env["WINEPREFIX"]).is_dir())
            result=subprocess.run([plan.executable,*plan.args],env=env,text=True,capture_output=True,check=True,timeout=5)
            self.assertEqual(result.stdout.splitlines(),[str(game),str(proton),env["WINEPREFIX"],"umu-default","1","0"])
            other=root/"other.exe";other.write_bytes(b"fixture")
            self.assertNotEqual(proton_environment(other,proton,{},finder=finder,data_root=root/"prefixes")["WINEPREFIX"],env["WINEPREFIX"])
    def test_missing_and_invalid_engine(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):review_proton(None)
            with self.assertRaises(ValueError):review_proton("relative")
            with self.assertRaises(ValueError):review_proton(root)
            (root/"toolmanifest.vdf").write_text("fixture")
            (root/"proton").write_text("fixture")
            with self.assertRaises(ValueError):review_proton(root)
            (root/"proton").chmod(0o700)
            with self.assertRaises(ValueError):review_proton(root,finder=lambda _:None)
