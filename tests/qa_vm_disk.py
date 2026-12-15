"""Real qemu-img creation using a sparse disposable image; capacity is a simulated input."""
import sys,tempfile,subprocess,json
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from vm_disk import create_disk,inspect_disk,GIB
with tempfile.TemporaryDirectory() as d:
    target=Path(d)/"new.qcow2"
    result=create_disk(target,64,disk_usage=lambda _:SimpleNamespace(free=100*GIB))
    assert result==target
    assert inspect_disk(target).size_gib==64
    info=json.loads(subprocess.check_output(["qemu-img","info","--output=json",str(target)],text=True))
    assert info["virtual-size"]==64*GIB and info["format"]=="qcow2" and not info.get("backing-filename")
    assert target.stat().st_size<16*1024*1024
    try:create_disk(target,64,disk_usage=lambda _:SimpleNamespace(free=100*GIB))
    except FileExistsError:pass
    else:raise AssertionError("Existing disk must not be replaced")
print("PASS: real standalone QCOW2 creation and no-overwrite; space capacity simulated, no guest installed")
