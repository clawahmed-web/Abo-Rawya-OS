import sys,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from android_session import probe,AndroidSession
class SessionTests(unittest.TestCase):
    def test_missing_stopped_running_and_timeout(self):
        self.assertFalse(probe(finder=lambda _:None).installed)
        def fake(stdout,code=0):
            def run(args,**kw):
                self.assertEqual(args,["/usr/bin/waydroid","status"])
                self.assertEqual(kw["timeout"],3)
                return subprocess.CompletedProcess(args,code,stdout,"")
            return run
        finder=lambda _:"/usr/bin/waydroid"
        self.assertTrue(probe(finder,fake("Session: RUNNING\nContainer: RUNNING")).running)
        self.assertFalse(probe(finder,fake("Session: RUNNING\nContainer: STOPPED")).running)
        self.assertFalse(probe(finder,fake("Session: RUNNING\nContainer: RUNNING",1)).running)
        def timeout(*a,**k):raise subprocess.TimeoutExpired(a,3)
        self.assertFalse(probe(finder,timeout).running)
    def test_install_requires_valid_apk_and_session(self):
        import tempfile,zipfile
        from android_session import install_plan
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"app name.apk"
            with zipfile.ZipFile(p,"w") as z:z.writestr("AndroidManifest.xml",b"fixture")
            finder=lambda _:"/usr/bin/waydroid"
            runner=lambda *a,**k:subprocess.CompletedProcess(a,0,"Session: RUNNING\nContainer: RUNNING","")
            self.assertEqual(install_plan(p,finder,runner),("/usr/bin/waydroid",("app","install",str(p))))
            with self.assertRaises(ValueError):install_plan(p,lambda _:None,runner)
            p.write_bytes(b"invalid")
            with self.assertRaises(ValueError):install_plan(p,finder,runner)
    def test_android_desktop_plan(self):
        from android_session import desktop_plan
        finder=lambda _:"/usr/bin/waydroid"
        runner=lambda *a,**k:subprocess.CompletedProcess(a,0,"Session: RUNNING\nContainer: RUNNING","")
        self.assertEqual(desktop_plan(finder,runner),("/usr/bin/waydroid",("show-full-ui",)))
        with self.assertRaises(ValueError):desktop_plan(lambda _:None,runner)
