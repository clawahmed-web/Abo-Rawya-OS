"""Real guest file round-trip on Windows. Test-only kernel service; no host sharing."""
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from launcher import command,persistent_disk,verify_bundle

MARKER="/var/lib/rawya-vm-qa-marker"

def guest_run(root,disk,serial,action,token,expected):
    """Boot the exact ISO, run a fixed test service, and require clean VM shutdown."""
    args=command(root,4096,2,disk,serial)
    serial.unlink(missing_ok=True)
    # systemd.run-generator is enabled only in this CI process, never the launcher.
    # Multiple words must be quoted as a single kernel-command-line parameter.
    script=action+" && /bin/echo "+expected+" > /dev/ttyS0"
    args[-1]+=' systemd.run="/bin/sh -c \'%s\'" systemd.run_success_action=poweroff systemd.run_failure_action=poweroff'%script
    with serial.with_suffix(".qemu.log").open("wb") as log:
        proc=subprocess.Popen(args,cwd=root,stdout=log,stderr=subprocess.STDOUT)
        try:
            code=proc.wait(timeout=900)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=30)
            raise RuntimeError("Guest round-trip timed out")
    if code!=0 or not serial.is_file():
        raise RuntimeError("Guest did not exit successfully")
    lines=serial.read_bytes().replace(b"\r",b"").splitlines()
    if expected.encode() not in lines:
        raise RuntimeError("Guest did not emit exact success marker: "+expected)
    if not any(b"Power down" in line or b"Powering off" in line or b"Reached target System Power Off" in line for line in lines):
        raise RuntimeError("No guest shutdown evidence")
    print("PASS: "+expected,flush=True)

def main():
    root=Path(sys.argv[1]).resolve()
    out=Path("vm-evidence").resolve()
    out.mkdir(exist_ok=True)
    verify_bundle(root)
    token=uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="rawya-roundtrip-") as tmp:
        disk=persistent_disk(root,Path(tmp)/"storage")
        write="test ! -e "+MARKER+" && echo "+token+" > "+MARKER+" && sync"
        read="grep -Fxq "+token+" "+MARKER
        guest_run(root,disk,out/"persistent-write.log",write,token,"RAWYA_PERSIST_WRITE_"+token)
        guest_run(root,disk,out/"persistent-read.log",read,token,"RAWYA_PERSIST_READ_"+token)
        guest_run(root,None,out/"temporary-write.log",write,token,"RAWYA_TEMP_WRITE_"+token)
        guest_run(root,None,out/"temporary-absent.log","test ! -e "+MARKER,token,"RAWYA_TEMP_ABSENT_"+token)
    print("PASS: guest write, shutdown, restart and read; temporary changes discarded",flush=True)

if __name__=="__main__":main()
