"""Boot a self-authored 512-byte x86 fixture in QEMU, not Windows or the ISO."""
from pathlib import Path
import shutil,subprocess,tempfile
assert shutil.which("qemu-system-x86_64") and shutil.which("qemu-img")
# 16-bit BIOS guest: output a known byte to debugcon, then exit through
# QEMU's test-only isa-debug-exit device. Only disposable local image, no network or host mount.
code=bytes.fromhex("ba e9 00 b0 52 ee ba f4 00 b0 10 ee fa f4 eb fc")
with tempfile.TemporaryDirectory() as d:
    root=Path(d);boot=root/"fixture.img";disk=root/"empty.qcow2"
    boot.write_bytes(code+b"\x00"*(510-len(code))+b"\x55\xaa")
    subprocess.run(["qemu-img","create","-f","qcow2",str(disk),"64M"],check=True,timeout=10,capture_output=True)
    result=subprocess.run(["qemu-system-x86_64","-accel","tcg","-m","64","-display","none","-serial","none","-monitor","none","-net","none","-no-reboot","-drive",f"file={boot},format=raw","-debugcon","stdio","-device","isa-debug-exit,iobase=0xf4,iosize=0x04"],capture_output=True,timeout=30)
    assert result.returncode==33 and result.stdout==b"R", (result.returncode,result.stdout,result.stderr)
print("PASS: real QEMU x86 BIOS guest executed; qcow2 creation succeeded. TCG only; no Windows or KVM validation.")
