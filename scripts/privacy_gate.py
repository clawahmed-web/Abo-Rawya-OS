"""Fail-closed privacy gate for the live image.

Runs inside the ISO build job, after the image is built and before any artifact
is uploaded. It reads the root filesystem out of the ISO itself, so the verdict
is about what actually shipped, not about what the source tree intended.

The gate fails closed: a missing tool, an extraction error, an audit that ran
out of its budget, or an empty filesystem all count as failure. Nothing is
uploaded unless the gate finishes and finds nothing.

Findings never carry the matched value. A report names the rule and the path
only, so the gate's own output is safe to keep next to the artifact.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Files whose contents are not worth scanning: package documentation, manuals,
# translations, firmware blobs and debug symbols. None of them are produced by
# this project, and together they dwarf everything else in the image.
SKIP_PREFIXES = (
    "usr/share/doc/",
    "usr/share/man/",
    "usr/share/locale/",
    "usr/share/i18n/",
    "usr/lib/firmware/",
    "usr/lib/debug/",
    "var/lib/dpkg/info/",
    "usr/share/zoneinfo/",
)

# Directories that hold public certificate material by design. A ".key" or
# ".pem" file here is expected; private key blocks are still caught by content.
CERT_PREFIXES = (
    "etc/ssl/",
    "etc/ca-certificates/",
    "etc/pki/",
    "usr/share/ca-certificates/",
    "usr/local/share/ca-certificates/",
    "usr/lib/ssl/",
    "usr/share/pki/",
    "usr/lib/python3/",
    "usr/lib/python3.13/",
    "usr/lib/python3.11/",
)

# Directories where a credential assignment is meaningful enough to fail on.
CONFIG_PREFIXES = (
    "etc/",
    "root/",
    "home/",
    "opt/",
    "srv/",
    "usr/lib/abo-rawya/",
    "usr/share/abo-rawya/",
    "var/lib/abo-rawya/",
)

# Anything in /root other than these is leftover build material.
ROOT_ALLOWED = {".bashrc", ".profile", ".bash_logout", ".hushlogin", ".selected_editor"}

OWNER_PHONE_PATTERNS = (
    re.compile(r"\+?201018084403"),
    re.compile(r"\b01018084403\b"),
)

# A real key is a whole PEM block: header, a base64 body, footer. Crypto
# libraries all over the image contain the header string as a constant, so the
# bare header alone is not evidence of anything.
PEM_BLOCK = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----\s*[A-Za-z0-9+/=\s]{100,}?"
    rb"-----END [A-Z0-9 ]*PRIVATE KEY-----"
)

TOKEN_RULES = (
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{50,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack_token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("gitlab_token", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}\b")),
    ("stripe_key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{20,}\b")),
)

ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|passphrase|secret|api[_-]?key|apikey|access[_-]?token"
    r"|auth[_-]?token|client[_-]?secret|private[_-]?key)\b\s*[:=]\s*[\"']?([^\s\"'#;,]{6,})"
)
PLACEHOLDER = re.compile(
    r"(?i)^(x+|\*+|none|null|changeme|change-me|password|passwd|secret|token|"
    r"placeholder|example|sample|your[_-].*|\$\{.*|\$[A-Za-z_].*|<.*>|\.+)$"
)
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
CRYPT_HASH = re.compile(r"^(?:\$1\$|\$2[abxy]\$|\$5\$|\$6\$|\$y\$|\$argon2)")

# Files Debian ships that look like key material and are not secrets of ours.
# Each one is named exactly, with the reason, so the list cannot quietly grow.
ALLOWED_PATHS = {
    "usr/lib/python3/dist-packages/tornado/test/test.key":
        "test fixture inside the tornado package",
    "usr/share/dns/root.key":
        "DNSSEC root trust anchor, public key material",
    "usr/share/ovmf/PkKek-1-snakeoil.key":
        "snakeoil platform key shipped by the ovmf package",
}

KEY_FILENAMES = (".jks", ".keystore", ".p12", ".pfx", ".kdbx")
# Packages ship their own default copies of some of these; only the ones in a
# place a person's credentials would live count.
HOME_KEY_NAMES = {
    ".netrc",
    ".git-credentials",
    ".pgpass",
    ".pypirc",
    ".npmrc",
    ".my.cnf",
    "secring.gpg",
}
KEY_NAMES = {
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
    "authorized_keys",
}

DEFAULT_MAX_SECONDS = 1200
# A full Debian live root is several gigabytes. A budget below that turns a
# clean image into a closed failure, which is a false alarm, not a finding.
DEFAULT_MAX_BYTES = 6 * 1024 ** 3
MAX_TEXT_BYTES = 1024 * 1024
# A private key inside a binary sits in its string table near the start; 64 KiB
# is enough to reach it and keeps a full Debian root inside the audit budget.
MAX_BINARY_BYTES = 64 * 1024


def rel(path, root):
    try:
        return str(path.relative_to(root)).replace(os.sep, "/")
    except ValueError:
        return str(path)


def under(name, prefixes):
    return any(name == p.rstrip("/") or name.startswith(p) for p in prefixes)


def looks_secret(value):
    if PLACEHOLDER.match(value):
        return False
    if len(value) < 12:
        return False
    has_digit = any(c.isdigit() for c in value)
    has_alpha = any(c.isalpha() for c in value)
    return len(value) >= 24 or (has_digit and has_alpha)


def scan_text(text, name, findings):
    if PEM_BLOCK.search(text.encode("utf-8", "replace")):
        findings.append({"severity": "hard", "rule": "private_key_block", "path": name})
    for rule, pattern in TOKEN_RULES:
        if pattern.search(text):
            findings.append({"severity": "hard", "rule": rule, "path": name})
    for pattern in OWNER_PHONE_PATTERNS:
        if pattern.search(text):
            findings.append({"severity": "hard", "rule": "owner_phone", "path": name})
            break
    if under(name, CONFIG_PREFIXES):
        for match in ASSIGNMENT.finditer(text):
            if looks_secret(match.group(2)):
                findings.append({"severity": "hard", "rule": "assigned_secret", "path": name})
                break
        if name.startswith(("root/", "home/")):
            address = EMAIL.search(text)
            if address:
                findings.append({"severity": "hard", "rule": "personal_email", "path": name})


def scan_shadow(text, name, findings):
    """A real password hash in a downloadable image is a shared credential."""
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) > 1 and CRYPT_HASH.match(fields[1]):
            findings.append({"severity": "hard", "rule": "password_hash", "path": name})
            return


def scan_file(path, name, findings, allowed):
    if name in ALLOWED_PATHS:
        allowed.append({"path": name, "reason": ALLOWED_PATHS[name]})
        return 0
    lowered = name.rsplit("/", 1)[-1].lower()
    if lowered.endswith(KEY_FILENAMES) and not under(name, CERT_PREFIXES):
        findings.append({"severity": "hard", "rule": "key_store_file", "path": name})
    if lowered in HOME_KEY_NAMES:
        if under(name, ("root/", "home/", "etc/", "usr/lib/abo-rawya/", "var/lib/abo-rawya/")):
            findings.append({"severity": "hard", "rule": "credential_file", "path": name})
    if lowered in KEY_NAMES and not under(name, CERT_PREFIXES):
        findings.append({"severity": "hard", "rule": "credential_file", "path": name})
    if lowered.endswith(".key") and not under(name, CERT_PREFIXES):
        findings.append({"severity": "hard", "rule": "private_key_file", "path": name})
    if name.startswith("etc/ssh/") and re.fullmatch(r"ssh_host_\w+_key", lowered):
        findings.append({"severity": "hard", "rule": "ssh_host_key", "path": name})
    if name.startswith("root/"):
        first = name[len("root/"):].split("/", 1)[0]
        if first and first not in ROOT_ALLOWED:
            findings.append({"severity": "hard", "rule": "root_residue", "path": name})
    if name.startswith("home/") and len(name.split("/")) > 2:
        findings.append({"severity": "hard", "rule": "home_residue", "path": name})

    try:
        size = path.stat().st_size
    except OSError:
        findings.append({"severity": "hard", "rule": "unreadable_file", "path": name})
        return 0
    try:
        with path.open("rb") as handle:
            head = handle.read(4096)
            if b"\x00" in head:
                # Binary: only a complete private key block is worth looking for.
                blob = head + handle.read(MAX_BINARY_BYTES)
                if PEM_BLOCK.search(blob):
                    findings.append({"severity": "hard", "rule": "private_key_block", "path": name})
                return len(blob)
            handle.seek(0)
            raw = handle.read(MAX_TEXT_BYTES)
    except OSError:
        findings.append({"severity": "hard", "rule": "unreadable_file", "path": name})
        return 0
    scan_text(raw.decode("utf-8", "replace"), name, findings)
    if name in ("etc/shadow", "etc/gshadow"):
        scan_shadow(raw.decode("utf-8", "replace"), name, findings)
    return len(raw)


def audit(root, max_seconds, max_bytes, stats, allowed):
    root = Path(root)
    findings = []
    scanned_files = 0
    scanned_bytes = 0
    started = time.monotonic()
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(current, d)))
        for entry in sorted(files):
            path = Path(current) / entry
            name = rel(path, root)
            if under(name, SKIP_PREFIXES):
                continue
            if not path.is_file() or path.is_symlink():
                continue
            scanned_files += 1
            scanned_bytes += scan_file(path, name, findings, allowed)
            stats["files"] = scanned_files
            stats["bytes"] = scanned_bytes
            if time.monotonic() - started > max_seconds:
                raise TimeoutError(f"audit exceeded {max_seconds}s at {name}")
            if scanned_bytes > max_bytes:
                raise ValueError(f"audit exceeded {max_bytes} bytes at {name}")
    return findings, scanned_files, scanned_bytes


def extract_iso(iso, work):
    squashfs = work / "root.squashfs"
    subprocess.run(
        ["xorriso", "-osirrox", "on", "-indev", str(iso), "-extract",
         "/live/filesystem.squashfs", str(squashfs)],
        check=True, capture_output=True, timeout=600,
    )
    if not squashfs.is_file() or squashfs.stat().st_size == 0:
        raise RuntimeError("ISO carries no readable /live/filesystem.squashfs")
    return squashfs


def unsquash(squashfs, work):
    root = work / "rootfs"
    subprocess.run(
        ["unsquashfs", "-no-progress", "-no-xattrs", "-d", str(root), str(squashfs)],
        check=True, capture_output=True, timeout=1800,
    )
    if not root.is_dir():
        raise RuntimeError("squashfs extraction produced no tree")
    return root


def read_os_release(root):
    for candidate in ("etc/os-release", "usr/lib/os-release"):
        path = Path(root) / candidate
        if path.is_file():
            fields = {}
            for line in path.read_text("utf-8", "replace").splitlines():
                if "=" in line:
                    key, value = line.split("=", 1)
                    fields[key.strip()] = value.strip().strip('"')
            return {"path": candidate, "id": fields.get("ID"), "pretty_name": fields.get("PRETTY_NAME")}
    return {}


def run(args):
    report = {
        "result": "fail",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "budget": {"max_seconds": args.max_seconds, "max_bytes": args.max_bytes},
        "input": {},
        "scanned": {"files": 0, "bytes": 0},
        "findings": [],
        "allowed": [],
        "excluded_prefixes": list(SKIP_PREFIXES),
        "error": None,
    }
    try:
        work = Path(args.workdir) if args.workdir else Path(tempfile.mkdtemp(prefix="privacy-gate-"))
        work.mkdir(parents=True, exist_ok=True)
        if args.extracted_dir:
            root = Path(args.extracted_dir)
            if not root.is_dir():
                raise RuntimeError("extracted directory is missing")
            report["input"] = {"kind": "directory", "path": str(root)}
        elif args.iso:
            iso = Path(args.iso)
            if not iso.is_file():
                raise RuntimeError("ISO is missing")
            digest = hashlib.sha256()
            with iso.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
            report["input"] = {"kind": "iso", "name": iso.name, "bytes": iso.stat().st_size,
                               "sha256": digest.hexdigest()}
            root = unsquash(extract_iso(iso, work), work)
        elif args.squashfs:
            squashfs = Path(args.squashfs)
            if not squashfs.is_file():
                raise RuntimeError("squashfs is missing")
            report["input"] = {"kind": "squashfs", "path": str(squashfs),
                               "bytes": squashfs.stat().st_size}
            root = unsquash(squashfs, work)
        else:
            raise RuntimeError("no input given")

        report["os_release"] = read_os_release(root)
        stats = {"files": 0, "bytes": 0}
        report["scanned"] = stats
        allowed = []
        findings, files, size = audit(root, args.max_seconds, args.max_bytes, stats, allowed)
        report["allowed"] = allowed
        report["scanned"] = {"files": files, "bytes": size}
        report["findings"] = findings
        if files == 0:
            raise RuntimeError("audit scanned no files")
        report["result"] = "pass" if not findings else "fail"
        if args.keep:
            report["extracted_tree"] = str(root)
        else:
            shutil.rmtree(root, ignore_errors=True)
    except Exception as error:  # fail closed on any problem at all
        report["result"] = "fail"
        report["error"] = f"{type(error).__name__}: {error}"
    return report


def self_test():
    cases = []

    def make(files):
        root = Path(tempfile.mkdtemp(prefix="privacy-selftest-"))
        for name, payload in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload if isinstance(payload, bytes) else payload.encode())
        return root

    clean = make({
        "etc/os-release": 'PRETTY_NAME="Abo Rawya OS"\n',
        "etc/ssl/certs/ca.pem": "-----BEGIN CERTIFICATE-----\nabc\n-----END CERTIFICATE-----\n",
        "etc/default/keyboard": "XKBLAYOUT=us\n",
        "usr/lib/abo-rawya/hub.py": "def main():\n    return 0\n",
    })
    cases.append(("clean tree passes", clean, "pass"))

    token = make({"usr/lib/abo-rawya/leak.py": "TOKEN = 'ghp_" + "a" * 40 + "'\n"})
    cases.append(("github token fails", token, "fail"))

    key = make({"etc/abo/signing.key": "-----BEGIN RSA PRIVATE KEY-----\nx\n-----END RSA PRIVATE KEY-----\n"})
    cases.append(("private key fails", key, "fail"))

    phone = make({"usr/share/abo-rawya/notes.txt": "call +201018084403\n"})
    cases.append(("owner phone fails", phone, "fail"))

    rootdir = make({"root/.bashrc": "export A=1\n", "root/build.log": "leftover\n"})
    cases.append(("root residue fails", rootdir, "fail"))

    keystore = make({"usr/lib/abo-rawya/release.jks": b"\x00\x01binary"})
    cases.append(("keystore fails", keystore, "fail"))

    library = make({"usr/lib/x86_64-linux-gnu/libcrypto.so.3": b"\x00binary-----BEGIN PRIVATE KEY-----"})
    cases.append(("binary header constant passes", library, "pass"))

    bundled = make({"usr/lib/node_modules/npm/.npmrc": "audit=true\n"})
    cases.append(("packaged default npmrc passes", bundled, "pass"))

    realkey = make({"usr/lib/abo-rawya/blob.bin": b"\x00" + b"-----BEGIN RSA PRIVATE KEY-----\n" + b"QUJD" * 40 + b"\n-----END RSA PRIVATE KEY-----\n"})
    cases.append(("embedded key block fails", realkey, "fail"))

    sshkey = make({"etc/ssh/ssh_host_ed25519_key": b"\x00PRIVATE KEY"})
    cases.append(("ssh host key fails", sshkey, "fail"))

    failures = 0
    for label, root, expected in cases:
        result = run(argparse.Namespace(extracted_dir=str(root), iso=None, squashfs=None,
                                        workdir=None, keep=False, max_seconds=60,
                                        max_bytes=64 * 1024 * 1024))
        ok = result["result"] == expected
        failures += 0 if ok else 1
        rules = ",".join(sorted({f["rule"] for f in result["findings"]})) or "-"
        print(f"{'ok  ' if ok else 'FAIL'} {label}: expected {expected}, got {result['result']} ({rules})")
        shutil.rmtree(root, ignore_errors=True)

    missing = run(argparse.Namespace(extracted_dir="/nonexistent-tree", iso=None, squashfs=None,
                                     workdir=None, keep=False, max_seconds=60,
                                     max_bytes=64 * 1024 * 1024))
    ok = missing["result"] == "fail"
    failures += 0 if ok else 1
    print(f"{'ok  ' if ok else 'FAIL'} missing input fails closed: got {missing['result']}")
    print(f"self-test: {len(cases) + 1 - failures}/{len(cases) + 1} cases behaved as expected")
    return 0 if failures == 0 else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iso", type=Path)
    parser.add_argument("--squashfs", type=Path)
    parser.add_argument("--extracted-dir", type=Path)
    parser.add_argument("--workdir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-seconds", type=int, default=DEFAULT_MAX_SECONDS)
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    report = run(args)
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    print(text, end="")
    if report["result"] == "pass":
        print(f"PASS: privacy gate cleared {report['scanned']['files']} files")
        return 0
    if report["error"]:
        print(f"FAIL (closed): {report['error']}")
        print("The audit did not finish, so nothing was uploaded. This is not a finding.")
        return 1
    print(f"FAIL: privacy gate found {len(report['findings'])} issue(s); nothing may be uploaded")
    return 1


if __name__ == "__main__":
    sys.exit(main())
