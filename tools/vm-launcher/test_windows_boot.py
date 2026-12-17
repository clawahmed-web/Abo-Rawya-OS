"""Actual Windows QEMU boot smoke; verifies readiness, not persistence roundtrip."""
import re,subprocess,sys,time
from pathlib import Path
from launcher import command,persistent_disk,verify_bundle

root=Path(sys.argv[1]).resolve()
out=Path("vm-evidence").resolve();out.mkdir(exist_ok=True)
verify_bundle(root)
disk=persistent_disk(root,out/"storage")
for name,drive in (("temporary",None),("persistent",disk)):
    serial=out/(name+".log")
    serial.unlink(missing_ok=True)
    with (out/(name+"-qemu.log")).open("wb") as log:
        args=command(root,4096,2,drive,serial)
        args[-1]+=" rawya.gui_probe=1 systemd.log_color=0"
        proc=subprocess.Popen(args,cwd=root,stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+900
            while time.monotonic()<deadline:
                if proc.poll() is not None:raise RuntimeError(name+" QEMU exited")
                if serial.exists():
                    data=serial.read_bytes()
                    if re.search(rb"(?m)^RAWYA_GUI_READY session=[^\s]+ type=(wayland|x11)(?:\s|$)",data.replace(b"\r",b"")):
                        print("PASS: Windows QEMU "+name+" KDE desktop session readiness",flush=True)
                        break
                time.sleep(5)
            else:raise RuntimeError(name+" readiness timed out")
        finally:
            proc.terminate()
            proc.wait(timeout=30)
print("PASS: actual Windows QEMU boot in both modes; persistence roundtrip not certified")
