"""Exercise the real SquashFS inspection path on a small synthetic live root."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from verify_live_payload import requested_packages,CRITICAL

with tempfile.TemporaryDirectory() as d:
    temp=Path(d);live=temp/"live";live.mkdir()
    status=live/"var/lib/dpkg/status";status.parent.mkdir(parents=True)
    packages=requested_packages((ROOT/"config/package-lists/rawya.list.chroot").read_text())
    status.write_text("".join("Package: "+p+"\nStatus: install ok installed\n\n" for p in sorted(packages)))
    for name in CRITICAL:
        target=live/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/"config/includes.chroot"/name,target)
    image=temp/"fixture.squashfs";report=temp/"report.json"
    subprocess.run(["mksquashfs",str(live),str(image),"-noappend","-processors","1","-no-progress"],check=True,timeout=60)
    args=[sys.executable,str(ROOT/"scripts/verify_live_payload.py"),str(image),"--output",str(report)]
    subprocess.run(args,check=True,timeout=90)
    result=json.loads(report.read_text())
    assert set(result["requested_installed"])==packages
    assert set(result["verified_files"])==set(CRITICAL)
    (live/CRITICAL[0]).write_text("stale fixture")
    image.unlink()
    subprocess.run(["mksquashfs",str(live),str(image),"-noappend","-processors","1","-no-progress"],check=True,timeout=60)
    report.unlink()
    result=subprocess.run(args,capture_output=True,text=True,timeout=90)
    assert result.returncode!=0 and "differs from source" in result.stderr and not report.exists()
    print("PASS: real SquashFS fixture accepted; stale source rejected")
