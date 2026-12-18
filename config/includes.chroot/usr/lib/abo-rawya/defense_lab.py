"""Local, read-only defensive lab operations. No network or shell commands."""
import hashlib
import hmac
import json
import os
import re
import stat
import sys

from install_profiles import PROFILES
from package_inventory import ReviewError, installed_packages

LAB_PACKAGES = tuple(sorted(PROFILES["cybersecurity"].packages))
MAX_FILE_BYTES = 64 * 1024 * 1024
_DIGEST = re.compile(r"[0-9a-fA-F]{64}")


class LabError(ValueError):
    """Stable error code; the UI localizes it without exposing file contents."""


def tool_inventory(reader=installed_packages):
    try:
        installed = reader()
    except (ReviewError, OSError):
        return {name: "unknown" for name in LAB_PACKAGES}
    return {name: "installed" if name in installed else "not-installed"
            for name in LAB_PACKAGES}


def validate_expected(expected):
    if not isinstance(expected, str):
        raise LabError("invalid-digest")
    expected = expected.strip()
    if expected and not _DIGEST.fullmatch(expected):
        raise LabError("invalid-digest")
    return expected.lower()


def _identity(metadata):
    return (metadata.st_dev, metadata.st_ino, metadata.st_size,
            metadata.st_mtime_ns, metadata.st_ctime_ns)


def _check_regular(metadata):
    if not stat.S_ISREG(metadata.st_mode):
        raise LabError("not-regular")
    if metadata.st_size > MAX_FILE_BYTES:
        raise LabError("too-large")


def file_integrity(path, expected=""):
    """Hash an explicitly selected regular file without altering or executing it."""
    expected = validate_expected(expected)
    if not isinstance(path, (str, os.PathLike)) or not os.path.isabs(path):
        raise LabError("invalid-path")
    try:
        initial = os.stat(path, follow_symlinks=False)
        _check_regular(initial)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            opened = os.fstat(fd)
            _check_regular(opened)
            if _identity(initial) != _identity(opened):
                raise LabError("changed")
            digest = hashlib.sha256()
            total = 0
            while True:
                block = os.read(fd, min(1024 * 1024, MAX_FILE_BYTES - total + 1))
                if not block:
                    break
                total += len(block)
                if total > MAX_FILE_BYTES:
                    raise LabError("too-large")
                digest.update(block)
            final = os.fstat(fd)
            current = os.stat(path, follow_symlinks=False)
            if (total != opened.st_size or _identity(opened) != _identity(final)
                    or _identity(opened) != _identity(current)):
                raise LabError("changed")
        finally:
            os.close(fd)
    except OSError as exc:
        raise LabError("unreadable") from exc
    actual = digest.hexdigest()
    outcome = "computed" if not expected else ("match" if hmac.compare_digest(actual, expected) else "mismatch")
    return {"digest": actual, "bytes": total, "outcome": outcome}


def main(args):
    try:
        if args == ["inventory"]:
            result = {"inventory": tool_inventory()}
        elif len(args) == 3 and args[0] == "integrity":
            result = file_integrity(args[1], args[2])
        else:
            raise LabError("invalid-operation")
    except LabError as error:
        print(json.dumps({"error": str(error)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
