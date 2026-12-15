import hashlib
import json
import os
import pathlib
import socket
import sys
import time

def capture_schedule(profile):
    if profile == 'full':
        return 30, 30
    if profile == 'quick':
        return 12, 15
    raise ValueError('Unknown capture profile')

def validate_ppm(data):
    # QEMU screendump emits binary P6 with a three-line header.
    parts = data.split(b'\n', 3)
    if len(parts) != 4 or parts[0] != b'P6' or parts[2] != b'255':
        raise ValueError('Invalid P6 header')
    dimensions = parts[1].split()
    if len(dimensions) != 2 or not all(x.isdigit() and len(x) <= 5 for x in dimensions):
        raise ValueError('Invalid P6 dimensions')
    width, height = map(int, dimensions)
    if not (1 <= width <= 16384 and 1 <= height <= 16384):
        raise ValueError('P6 dimensions out of bounds')
    if len(parts[3]) != width * height * 3:
        raise ValueError('Incomplete or oversized P6 raster')
    return width, height

def verify_transitions(out):
    names = ('before-next.ppm', 'after-next.ppm', 'setup-options.ppm')
    hashes = {}
    pixel_hashes = set()
    for name in names:
        data = (out / name).read_bytes()
        try:
            width, height = validate_ppm(data)
        except ValueError as exc:
            raise ValueError('Invalid screenshot: ' + name) from exc
        # Compare canonical geometry and RGB data, not mutable header spacing.
        pixels = data.split(b'\n', 3)[3]
        digest = hashlib.sha256(f'{width} {height}\n'.encode() + pixels).hexdigest()
        if digest in pixel_hashes:
            raise ValueError('Installer transition screenshots have identical pixels')
        pixel_hashes.add(digest)
        hashes[name] = hashlib.sha256(data).hexdigest()
    return hashes

def capture(sock, out):
    profile = os.environ.get('RAWYA_BOOT_PROFILE', 'full')
    count, interval = capture_schedule(profile)
    for _ in range(100):
        if pathlib.Path(sock).exists():
            break
        time.sleep(.1)
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(30)
        s.connect(sock)
        with s.makefile("rwb") as stream:
            greeting = json.loads(stream.readline())
            def command(name, **args):
                stream.write((json.dumps({"execute": name, "arguments": args})+"\n").encode())
                stream.flush()
                while True:
                    reply = json.loads(stream.readline())
                    if "error" in reply:
                        raise RuntimeError(reply)
                    if "return" in reply:
                        return reply["return"]
            command("qmp_capabilities")
            evidence = {"greeting": greeting, "tpm": command("query-tpm")}
            assert evidence["tpm"]
            # Deliver Enter during the initial CD boot prompt, not during setup.
            for _ in range(20):
                command("send-key", keys=[{"type": "qcode", "data": "ret"}], **{"hold-time": 100})
                time.sleep(.5)
            evidence["boot_key_sent"] = True
            evidence['profile'] = profile
            for i in range(count):
                time.sleep(interval)
                command("screendump", filename=str(out / f"boot-{i}.ppm"))
            # Observe the next installer page without starting installation.
            command("screendump", filename=str(out / "before-next.ppm"))
            command("send-key", keys=[{"type": "qcode", "data": "ret"}], **{"hold-time": 100})
            time.sleep(15)
            command("screendump", filename=str(out / "after-next.ppm"))
            evidence["next_key_sent"] = True
            # Advance once from keyboard settings to the setup-option screen.
            # Do not accept installation terms or select any disk.
            command("send-key", keys=[{"type": "qcode", "data": "ret"}], **{"hold-time": 100})
            time.sleep(15)
            command("screendump", filename=str(out / "setup-options.ppm"))
            evidence["keyboard_next_sent"] = True
            evidence["status"] = command("query-status")
            evidence["screenshot_hashes"] = verify_transitions(out)
            (out / "qmp.json").write_text(json.dumps(evidence, indent=2))
            assert evidence["status"]["running"]

if __name__ == "__main__":
    capture(sys.argv[1], pathlib.Path(sys.argv[2]).resolve())
