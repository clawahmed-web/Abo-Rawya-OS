"""Export reviewed, scanned EXE bytes as read-only guest transfer media.

No VM is started or modified here. No host directory is shared.
"""
import os
import stat
import subprocess
import tempfile
from pathlib import Path
from exe_identity import identify, require_same
from exe_stage import stage_exe
from exe_scan import require_scan
from pe_inspect import inspect_pe

XORRISO = "/usr/bin/xorriso"


def export_media(source, expected, destination, *, scanner=require_scan, runner=subprocess.run):
    dest = Path(destination).absolute()
    if dest.suffix.lower() != ".iso":
        raise ValueError("Choose a new .iso file")
    if dest.exists() or dest.is_symlink():
        raise FileExistsError("Transfer media must not overwrite an existing file")
    directory, staged = stage_exe(source, expected)
    try:
        info = inspect_pe(staged)
        if info.kind != "application" or info.architecture not in ("x86", "x86_64") or info.subsystem not in (2, 3):
            raise ValueError("Unsupported Windows application")
        before = identify(staged)
        scanner(staged, expected.sha256)
        require_same(staged, before)
        with tempfile.TemporaryDirectory(prefix=".rawya-media-", dir=dest.parent) as tmp:
            root = Path(tmp)
            iso = root / "transfer.iso"
            # Fixed guest-side filename avoids ISO graft-point interpretation of user names.
            payload = root / "payload"
            payload.mkdir(mode=0o700)
            app = payload / "APP.EXE"
            os.link(staged, app)
            # Hardlink creation changes ctime; rebind to the verified content.
            identity = identify(app)
            if identity.sha256 != expected.sha256:
                raise ValueError("Transfer payload differs from approved bytes")
            result = runner([XORRISO, "-as", "mkisofs", "-quiet", "-V", "RAWYA_EXE",
                             "-iso-level", "3", "-J", "-o", str(iso), str(payload)],
                            capture_output=True, text=True, timeout=120, check=False,
                            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
            if result.returncode:
                raise ValueError("ISO creation failed: " + result.stderr[:300])
            require_same(app, identity)
            # Extract the file from the completed ISO and compare actual guest-visible bytes.
            extracted = root / "extracted.exe"
            result = runner([XORRISO, "-osirrox", "on", "-indev", str(iso),
                             "-extract", "/APP.EXE", str(extracted)],
                            capture_output=True, text=True, timeout=120, check=False,
                            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
            if result.returncode or identify(extracted).sha256 != expected.sha256:
                raise ValueError("Transfer ISO payload verification failed")
            if not stat.S_ISREG(iso.lstat().st_mode):
                raise ValueError("Invalid ISO output")
            iso.chmod(0o400)
            os.link(iso, dest)  # atomic no-overwrite publication
        return dest
    finally:
        directory.cleanup()
