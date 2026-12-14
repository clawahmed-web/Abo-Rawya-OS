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
    def test_android_list_filters_invalid_and_duplicate_packages(self):
        from android_session import list_apps,AndroidApp
        finder=lambda _:"/usr/bin/waydroid"
        def runner(args,**kwargs):
            content="Session: RUNNING\nContainer: RUNNING" if args[-1]=="status" else "Name: Calendar\nPackage: org.example.calendar\nName: Invalid\nPackage: --bad\nName: Calendar\nPackage: org.example.calendar\n"
            return subprocess.CompletedProcess(args,0,content,"")
        self.assertEqual(list_apps(finder,runner),(AndroidApp("Calendar","org.example.calendar"),))
        with self.assertRaises(ValueError):list_apps(lambda _:None,runner)
    def test_app_launch_plan(self):
        from android_session import app_launch_plan
        finder=lambda _:"/usr/bin/waydroid"
        runner=lambda *a,**k:subprocess.CompletedProcess(a,0,"Session: RUNNING\nContainer: RUNNING","")
        self.assertEqual(app_launch_plan("org.example.app",finder,runner),("/usr/bin/waydroid",("app","launch","org.example.app")))
        with self.assertRaises(ValueError):app_launch_plan("--bad",finder,runner)
    def test_session_plan_guards(self):
        from android_session import session_plan
        finder=lambda _:"/usr/bin/waydroid"
        running=lambda *a,**k:subprocess.CompletedProcess(a,0,"Session: RUNNING\nContainer: RUNNING","")
        stopped=lambda *a,**k:subprocess.CompletedProcess(a,0,"Session: STOPPED\nContainer: STOPPED","")
        self.assertEqual(session_plan("start",finder,stopped),("/usr/bin/waydroid",("session","start")))
        self.assertEqual(session_plan("stop",finder,running),("/usr/bin/waydroid",("session","stop")))
        with self.assertRaises(ValueError):session_plan("start",finder,running)
        with self.assertRaises(ValueError):session_plan("stop",finder,stopped)
        with self.assertRaises(ValueError):session_plan("reset",finder,running)
