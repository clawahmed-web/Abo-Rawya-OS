import sys,tempfile,unittest,zipfile,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from apk_signature import verify
class SignatureTests(unittest.TestCase):
    def test_states(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.apk"
            with zipfile.ZipFile(p,"w") as z:z.writestr("AndroidManifest.xml",b"fixture")
            self.assertEqual(verify(p,finder=lambda _:None).state,"unavailable")
            def run(args,**kw):
                self.assertEqual(args,["/usr/bin/apksigner","verify","--print-certs",str(p)])
                return subprocess.CompletedProcess(args,0,"certificate","")
            self.assertEqual(verify(p,lambda _:"/usr/bin/apksigner",run).state,"verified")
            self.assertEqual(verify(p,lambda _:"/usr/bin/apksigner",lambda *a,**k:subprocess.CompletedProcess(a,1,"","bad")).state,"failed")
            def timeout(*a,**k):raise subprocess.TimeoutExpired(a,20)
            self.assertEqual(verify(p,lambda _:"/usr/bin/apksigner",timeout).state,"unavailable")
