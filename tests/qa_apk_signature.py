import sys,tempfile,zipfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from apk_signature import verify
assert shutil.which("apksigner"),"apksigner must be installed"
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"unsigned.apk"
    with zipfile.ZipFile(p,"w") as z:
        z.writestr("AndroidManifest.xml",b"intentionally invalid unsigned manifest")
    assert verify(p).state=="failed","real apksigner must reject this invalid APK"
print("PASS: real apksigner rejects malformed unsigned APK")
