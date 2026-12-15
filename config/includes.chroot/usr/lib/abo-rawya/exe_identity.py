"""Bounded read-only identity check for an EXE reviewed by the user."""
import hashlib
import os
import stat
from dataclasses import dataclass

MAX_EXE_BYTES = 512 * 1024 * 1024


@dataclass(frozen=True)
class Identity:
    metadata: tuple
    sha256: str


def _metadata(st):
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def identify(path, limit=MAX_EXE_BYTES):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= limit:
            raise ValueError("Not a regular EXE within the review size limit")
        digest = hashlib.sha256()
        remaining = before.st_size
        while remaining:
            chunk = os.read(fd, min(remaining, 1024 * 1024))
            if not chunk:
                raise ValueError("EXE truncated during review")
            digest.update(chunk)
            remaining -= len(chunk)
        after = os.fstat(fd)
        current = os.stat(path, follow_symlinks=False)
        if _metadata(before) != _metadata(after) or _metadata(after) != _metadata(current):
            raise ValueError("EXE changed during review")
        return Identity(_metadata(after), digest.hexdigest())
    finally:
        os.close(fd)


def require_same(path, expected):
    if expected is None or identify(path) != expected:
        raise ValueError("EXE changed since review; select it again")
