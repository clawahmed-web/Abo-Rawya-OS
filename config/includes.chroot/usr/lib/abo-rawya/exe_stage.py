"""Private, verified EXE staging for the existing trusted Wine launch path.

This reduces source-path replacement risk; it is not a same-UID sandbox.
"""
import hashlib
import os
import stat
import tempfile
from pathlib import Path
from exe_identity import MAX_EXE_BYTES, identify, _metadata


def stage_exe(source, expected):
    if expected is None:
        raise ValueError("EXE review required")
    source = Path(source)
    if source.suffix.lower() != ".exe":
        raise ValueError("Expected EXE")
    directory = tempfile.TemporaryDirectory(prefix="rawya-exe-")
    target = Path(directory.name) / source.name
    try:
        fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or
                    not 0 < before.st_size <= MAX_EXE_BYTES or
                    _metadata(before) != expected.metadata):
                raise ValueError("Source no longer matches reviewed EXE")
            digest = hashlib.sha256()
            remaining = before.st_size
            with target.open("xb") as out:
                while remaining:
                    chunk = os.read(fd, min(remaining, 1024 * 1024))
                    if not chunk:
                        raise ValueError("Source truncated during staging")
                    out.write(chunk)
                    digest.update(chunk)
                    remaining -= len(chunk)
                os.fchmod(out.fileno(), 0o400)
            if (_metadata(os.fstat(fd)) != expected.metadata or
                    _metadata(os.stat(source, follow_symlinks=False)) != expected.metadata or
                    digest.hexdigest() != expected.sha256):
                raise ValueError("Source changed during staging")
        finally:
            os.close(fd)
        if identify(target).sha256 != expected.sha256:
            raise ValueError("Staged EXE differs from reviewed content")
        return directory, target
    except BaseException:
        directory.cleanup()
        raise
