"""One SHA-256 of a file, the same answer on every Python the tests run on.

`hashlib.file_digest` arrived in Python 3.11. The build target has it, but a
developer or a sandbox on 3.10 does not, and a suite that is red there teaches
people to ignore red. This reads the file in chunks and hashes it directly when
the shortcut is missing: same digest, same verification, no skipped test.
"""
import hashlib

CHUNK = 1024 * 1024


def sha256(stream):
    """The SHA-256 of an open binary stream, from its current position."""
    shortcut = getattr(hashlib, "file_digest", None)
    if shortcut is not None:
        return shortcut(stream, "sha256").hexdigest()
    digest = hashlib.sha256()
    while True:
        block = stream.read(CHUNK)
        if not block:
            break
        digest.update(block)
    return digest.hexdigest()


def sha256_of(path):
    """The SHA-256 of a file on disk."""
    with open(path, "rb") as stream:
        return sha256(stream)
