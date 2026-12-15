"""Real xorriso and ClamAV guest-media fixture; does not start Windows."""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"))
from exe_identity import identify
from exe_scan import scan_exe
from exe_vm_media import export_media
from test_pe_inspect import fixture


def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        payload = fixture()
        source = root / "reviewed.exe"
        source.write_bytes(payload)
        signature = root / "test.hdb"
        marker = b"Rawya harmless test signature" * 10
        signature.write_text(f"{hashlib.md5(marker).hexdigest()}:{len(marker)}:Rawya.Test.Fixture\n")
        def runner(args, **kwargs):
            return subprocess.run([args[0], "--database=" + str(signature), *args[1:]], **kwargs)
        def scanner(path, digest):
            verdict = scan_exe(path, digest, runner=runner)
            assert verdict.state == "no-detection", verdict
            return verdict.detail
        iso = export_media(source, identify(source), root / "guest.iso", scanner=scanner)
        assert iso.stat().st_mode & 0o777 == 0o400
        output = root / "recovered.exe"
        subprocess.run(["/usr/bin/xorriso", "-osirrox", "on", "-indev", str(iso), "-extract", "/APP.EXE", str(output)], check=True, timeout=30, capture_output=True)
        assert output.read_bytes() == payload
        print("PASS: actual ClamAV and xorriso read-only transfer ISO; guest-visible bytes match.")
if __name__ == "__main__":
    main()
