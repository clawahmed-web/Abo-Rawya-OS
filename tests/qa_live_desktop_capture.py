"""Actual QEMU QMP screenshot fixture, not the Rawya desktop."""
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from live_desktop_capture import capture

# Set VGA 640x480 16-color mode, draw a 100-row swatch of each palette entry, signal
# completion on debugcon, then idle. This contains no OS or third-party code.
assembly = r"""
bits 16
org 0x7c00
xor ax,ax
mov ds,ax
mov ax,0x0012
int 0x10
xor cx,cx
xor dx,dx
paint:
mov ax,cx
and al,15
mov ah,0x0c
xor bh,bh
push cx
push dx
int 0x10
pop dx
pop cx
inc cx
cmp cx,640
jb paint
xor cx,cx
inc dx
cmp dx,100
jb paint
mov dx,0xe9
mov al,'R'
out dx,al
cli
idle:
hlt
jmp idle
times 510-($-$$) db 0
dw 0xaa55
"""
with tempfile.TemporaryDirectory() as d:
    root=Path(d);source=root/"fixture.asm";disk=root/"fixture.img";sock=root/"qmp.sock";marker=root/"debug.log"
    source.write_text(assembly)
    subprocess.run(["nasm","-f","bin",str(source),"-o",str(disk)],check=True,timeout=10)
    proc=subprocess.Popen(["qemu-system-x86_64","-accel","tcg","-m","64","-display","none","-monitor","none",
                           "-serial","none","-nic","none","-no-reboot","-qmp",f"unix:{sock},server=on,wait=off",
                           "-drive",f"file={disk},format=raw","-debugcon",f"file:{marker}"],
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            if proc.poll() is not None:raise RuntimeError("QEMU exited")
            if sock.exists() and marker.exists() and b"R" in marker.read_bytes():break
            time.sleep(.2)
        else:raise RuntimeError("Fixture readiness marker missing")
        capture(str(sock),root)
        assert (root/"desktop-ready.json").is_file()
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
print("PASS: actual QEMU QMP screenshot validation on synthetic VGA guest")
