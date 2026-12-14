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
