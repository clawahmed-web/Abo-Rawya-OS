import sys,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_tpm import probe

class TPMTests(unittest.TestCase):
    def test_supported(self):
        def run(args,**kwargs):
            self.assertEqual(args,["/usr/bin/swtpm","socket","--print-capabilities"])
            self.assertEqual(kwargs["timeout"],5)
            return subprocess.CompletedProcess(args,0,'{"features":["tpm-2.0"]}',"")
        self.assertTrue(probe(lambda _: "/usr/bin/swtpm",run)[0])
    def test_missing(self):
        self.assertFalse(probe(lambda _:None)[0])
    def test_unsupported_and_invalid(self):
        for data in ('{"features":["tpm-1.2"]}',"invalid","[]"):
            self.assertFalse(probe(lambda _:"swtpm",lambda *a,**k:subprocess.CompletedProcess(a,0,data,""))[0])
    def test_timeout(self):
        def run(*a,**k):raise subprocess.TimeoutExpired("swtpm",5)
        self.assertFalse(probe(lambda _:"swtpm",run)[0])
