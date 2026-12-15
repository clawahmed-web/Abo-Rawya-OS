"""Exercise the installed ClamAV binary with a harmless local test signature."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_identity import identify
from exe_scan import scan_exe


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        payload = b"Rawya harmless local detection fixture." * 8
        signature = root / "fixture.hdb"
        signature.write_text(f"{hashlib.md5(payload).hexdigest()}:{len(payload)}:Rawya.Test.Fixture\n")
        target = root / "sample.exe"
        def runner(args, **kwargs):
            # Only the test uses a synthetic database; production uses the system database.
            return subprocess.run([args[0], "--database=" + str(signature), *args[1:]], **kwargs)
        target.write_bytes(payload)
        blocked = scan_exe(target, identify(target).sha256, runner=runner)
        assert blocked.state == "blocked", blocked
        target.write_bytes(b"Independent harmless negative fixture." * 8)
        clear = scan_exe(target, identify(target).sha256, runner=runner)
        assert clear.state == "no-detection", clear
        print("Real ClamAV engine: local detection and negative fixture passed.")


if __name__ == "__main__":
    main()
