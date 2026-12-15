"""Local ClamAV preflight for reviewed private EXE copies; fail closed."""
import subprocess
from dataclasses import dataclass
from pathlib import Path
from exe_identity import identify, require_same

SCANNER = "/usr/bin/clamscan"


@dataclass(frozen=True)
class ScanResult:
    state: str
    detail: str


def scan_exe(path, expected_sha256, *, runner=subprocess.run):
    try:
        target = Path(path).absolute()
        before = identify(target)
        if before.sha256 != expected_sha256:
            return ScanResult("error", "Staged content does not match approved EXE")
        result = runner(
            [SCANNER, "--stdout", "--no-summary", "--max-filesize=512M",
             "--max-scansize=1024M", "--alert-exceeds-max=yes",
             "--alert-encrypted=yes", "--max-scantime=180000", "--", str(target)],
            capture_output=True, text=True, errors="replace", timeout=120,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, check=False,
        )
        require_same(target, before)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return ScanResult("error", "Scan unavailable or incomplete: " + str(exc))
    if result.returncode == 1:
        return ScanResult("blocked", "ClamAV reported a detection or a scan-limit alert")
    if (result.returncode == 0 and not result.stderr.strip() and
            result.stdout.strip() == str(target) + ": OK"):
        return ScanResult("no-detection", "ClamAV reported no detection; this is not a safety guarantee")
    return ScanResult("error", "ClamAV did not confirm a completed scan")


def require_scan(path, expected_sha256):
    result = scan_exe(path, expected_sha256)
    if result.state != "no-detection":
        raise ValueError(result.detail)
    return result.detail
