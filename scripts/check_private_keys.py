#!/usr/bin/env python3
"""Nothing private goes into the repository.

The signing key lives outside this tree on purpose. This check is what keeps it
that way: it looks at the files themselves, not at anybody's good intentions.
Run it over the tree (default) or over the paths you name.
"""
import os
import sys

# Built from parts so this file does not carry the markers it looks for.
_P = b"PRIVATE KEY"
MARKERS = (
    b"BEGIN PGP " + _P + b" BLOCK",
    b"BEGIN RSA " + _P,
    b"BEGIN DSA " + _P,
    b"BEGIN EC " + _P,
    b"BEGIN OPENSSH " + _P,
    b"PuTTY-User-Key" + b"-File",
)

PRIVATE_SUFFIXES = (".asc", ".gpg", ".key", ".pem", ".ppk")
PRIVATE_WORDS = ("secret", "private")

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache"}
MAX_BYTES = 8 * 1024 * 1024


def looks_private_name(name):
    lowered = name.lower()
    if not lowered.endswith(PRIVATE_SUFFIXES):
        return False
    return any(word in lowered for word in PRIVATE_WORDS)


def find_marker(path):
    """The marker this file carries, or None."""
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "rb") as handle:
            body = handle.read()
    except OSError:
        return None
    if b"\x00" in body[:4096]:
        return None
    for marker in MARKERS:
        if marker in body:
            return marker.decode("ascii")
    return None


def scan(paths):
    """Every finding, in a stable order. An empty list means the tree is clean."""
    findings = []
    for root in paths:
        if os.path.isfile(root):
            candidates = [root]
        else:
            candidates = []
            for base, dirs, files in os.walk(root):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for name in sorted(files):
                    candidates.append(os.path.join(base, name))
        for path in sorted(candidates):
            name = os.path.basename(path)
            marker = find_marker(path)
            if marker:
                findings.append({"path": path, "why": "private key block: %s" % marker})
            elif looks_private_name(name):
                findings.append({"path": path, "why": "file name says private key"})
    return findings


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    roots = argv or ["."]
    findings = scan(roots)
    if not findings:
        print("private key guard: clean (%d path(s) checked)" % len(roots))
        return 0
    print("private key guard: REFUSED — %d finding(s)" % len(findings))
    for item in findings:
        print("  %s — %s" % (item["path"], item["why"]))
    print("Remove the file from the tree. The signing key belongs outside the repository.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
