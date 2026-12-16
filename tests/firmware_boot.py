"""Boot ISO through firmware, without direct kernel injection. Capture evidence, not a desktop readiness verdict."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time


def iso_path(root):
    images = sorted(root.glob("*.iso"))
    if len(images) != 1:
        raise ValueError("Expected exactly one ISO")
    iso = images[0]
    checks = (root / "SHA256SUMS").read_text().splitlines()
    expected = [line.split()[0] for line in checks
                if len(line.split(maxsplit=1)) == 2
                and line.split(maxsplit=1)[1].lstrip("* ") == iso.name]
    if len(expected) != 1:
        raise ValueError("Missing or ambiguous ISO checksum")
    with iso.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected[0]:
        raise ValueError("ISO checksum mismatch")
    return iso.resolve()


def qmp(stream, command, arguments=None):
    request = {"execute": command}
    if arguments is not None:
        request["arguments"] = arguments
    stream.write(json.dumps(request).encode() + b"\n")
    stream.flush()
    while True:
        raw = stream.readline()
        if not raw:
            raise RuntimeError("QMP disconnected")
        result = json.loads(raw)
        if "error" in result:
            raise RuntimeError(str(result["error"]))
        if "return" in result:
            return result["return"]


def command(iso, firmware, temp):
    accel = "kvm" if os.access("/dev/kvm", os.R_OK | os.W_OK) else "tcg"
    cmd = ["qemu-system-x86_64", "-machine", "q35", "-accel", accel,
           "-m", "4096", "-smp", "2", "-nic", "none", "-display", "none",
           "-monitor", "none", "-no-reboot", "-boot", "order=d",
           "-cdrom", str(iso), "-qmp", "unix:" + str(temp / "qmp.sock") + ",server=on,wait=off"]
    if firmware == "uefi":
        code = Path("/usr/share/OVMF/OVMF_CODE_4M.fd")
        variables = Path("/usr/share/OVMF/OVMF_VARS_4M.fd")
        if not code.is_file() or not variables.is_file():
            raise FileNotFoundError("Matching OVMF 4M firmware files required")
        writable = temp / "vars.fd"
        shutil.copyfile(variables, writable)
        cmd += ["-drive", f"if=pflash,format=raw,readonly=on,file={code}",
                "-drive", f"if=pflash,format=raw,file={writable}"]
    return cmd


def run(root, firmware):
    out = Path("firmware-evidence").resolve()
    out.mkdir(exist_ok=True)
    iso = iso_path(root)
    with tempfile.TemporaryDirectory(prefix="rawya-") as directory:
        temp = Path(directory)
        with (out / "qemu.log").open("wb") as log:
            proc = subprocess.Popen(command(iso, firmware, temp), stdout=log, stderr=subprocess.STDOUT)
            try:
                deadline = time.monotonic() + 30
                while not (temp / "qmp.sock").exists():
                    if proc.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError("QEMU monitor unavailable")
                    time.sleep(0.25)
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(15)
                    sock.connect(str(temp / "qmp.sock"))
                    with sock.makefile("rwb") as stream:
                        greeting = json.loads(stream.readline())
                        if "QMP" not in greeting:
                            raise RuntimeError("Missing QMP greeting")
                        qmp(stream, "qmp_capabilities")
                        started = time.monotonic()
                        for seconds in (30, 90, 180, 300, 420):
                            time.sleep(max(0, started + seconds - time.monotonic()))
                            status = qmp(stream, "query-status")
                            if not status.get("running"):
                                raise RuntimeError(f"Guest stopped: {status}")
                            qmp(stream, "screendump", {"filename": str(out / f"{firmware}-{seconds}s.ppm")})
                            if seconds == 30:
                                # Select the default Live system entry; no disks attached.
                                qmp(stream, "send-key", {"keys":[{"type":"qcode","data":"ret"}],"hold-time":100})
                        (out / "result.json").write_text(json.dumps({
                            "firmware": firmware, "capture": "success", "default_entry_enter_sent": True,
                            "bootloader_verified": False, "desktop_verified": False,
                            "review": "Inspect captures; a running VM alone is not proof of boot."
                        }, indent=2))
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("firmware", choices=("bios", "uefi"))
    args = parser.parse_args()
    run(args.artifacts, args.firmware)
