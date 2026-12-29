#!/usr/bin/env python3
"""Nothing private goes into the repository.

The signing key lives outside this tree on purpose. This check is what keeps it
that way: it looks at the files themselves, not at anybody's good intentions.
Run it over the tree (default) or over the paths you name.
"""
import os
import re
import sys

# Built from parts so this file does not carry the markers it looks for.
_P = b"PRIVATE KEY"
BEGIN_RE = re.compile(rb"-----BEGIN [A-Z0-9 ]*" + _P + rb"(?: BLOCK)?-----")
END_RE = re.compile(rb"-----END [A-Z0-9 ]*" + _P + rb"(?: BLOCK)?-----")
BODY_CHARS = 200
PUTTY_HEAD = b"PuTTY-User-Key" + b"-File-"
PUTTY_BODY = b"Private-Lines:"

PRIVATE_SUFFIXES = (".asc", ".gpg", ".key", ".pem", ".ppk")
PRIVATE_WORDS = ("secret", "private")

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".mypy_cache", ".pytest_cache"}
MAX_BYTES = 8 * 1024 * 1024


def looks_private_name(name):
    lowered = name.lower()
    if not lowered.endswith(PRIVATE_SUFFIXES):
        return False
    return any(word in lowered for word in PRIVATE_WORDS)


def armored_key(body):
    """A real key has a BEGIN, an END, and a long base64 body between them.

    A scanner that looks for keys carries the words too; it does not carry the
    key. The body length is what tells the two apart.
    """
    for begin in BEGIN_RE.finditer(body):
        end = END_RE.search(body, begin.end())
        if not end:
            continue
        middle = re.sub(rb"\s", b"", body[begin.end():end.start()])
        if len(middle) < BODY_CHARS:
            continue
        if not re.fullmatch(rb"[A-Za-z0-9+/=]+", middle):
            continue
        return begin.group(0).decode("ascii", "replace")
    return None


def find_marker(path):
    """What this file carries that should not be here, or None."""
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return None
        with open(path, "rb") as handle:
            body = handle.read()
    except OSError:
        return None
    if b"\x00" in body[:4096]:
        return None
    marker = armored_key(body)
    if marker:
        return marker
    if PUTTY_HEAD in body and PUTTY_BODY in body:
        return "PuTTY private key"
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
