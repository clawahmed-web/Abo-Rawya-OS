"""Exercise real virsh against libvirt's disposable test driver, not a host VM."""
import subprocess,shutil,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from windows_vm import guests,canonical_id
assert shutil.which("virsh") and shutil.which("virt-viewer")
def test_driver(args,**kwargs):
    assert args[1:3]==["--connect","qemu:///session"]
    # Redirect only in this test; production code accepts local QEMU URIs only.
    return subprocess.run([args[0],"--connect","test:///default",*args[3:]],**kwargs)
items=guests("qemu:///session",runner=test_driver)
assert items and all(canonical_id(g.uuid)==g.uuid and g.name and g.state for g in items)
print("PASS: real virsh test-driver discovery:",[(g.name,g.state) for g in items])
subprocess.run(["virt-viewer","--version"],check=True,timeout=10)
print("PASS: VM viewer installed; no graphical guest session tested")
