#!/usr/bin/env python3
"""Check that published release assets really download, at the expected size and hash.

A release is only usable if the link a person clicks returns the bytes we think we
published. This script downloads each asset over the public URL — no token, the
same way a visitor would — hashes it while streaming, and reports the result as
JSON. It never writes a file: the bytes are hashed in memory and dropped.

Usage:
    verify_release_assets.py --repo OWNER/REPO --tag TAG --expect NAME=SIZE[:SHA256] ...

Exit code 0 only when every asset returned 200, the expected byte count and the
expected SHA-256 (when one was given).
"""
import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request

CHUNK = 1024 * 1024
MAX_BYTES = 8 * 1024 * 1024 * 1024
TIMEOUT = 60


def asset_url(repo, tag, name):
    if not repo or repo.count("/") != 1:
        raise ValueError("repo must be OWNER/REPO")
    if not tag or "/" in tag:
        raise ValueError("tag must not be empty or contain a slash")
    if not name or "/" in name:
        raise ValueError("asset name must not be empty or contain a slash")
    return "https://github.com/{}/releases/download/{}/{}".format(repo, tag, name)


def parse_expectation(text):
    """Turn NAME=SIZE[:SHA256] into a triple, refusing anything malformed."""
    if not isinstance(text, str) or "=" not in text:
        raise ValueError("each expectation must look like NAME=SIZE[:SHA256]")
    name, rest = text.split("=", 1)
    parts = rest.split(":")
    if len(parts) not in (1, 2):
        raise ValueError("an expectation has at most a size and a hash")
    try:
        size = int(parts[0])
    except ValueError as exc:
        raise ValueError("the expected size must be a whole number of bytes") from exc
    if size < 0 or size > MAX_BYTES:
        raise ValueError("the expected size is outside the supported range")
    digest = None
    if len(parts) == 2:
        digest = parts[1].lower()
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ValueError("the expected hash must be 64 hexadecimal characters")
    return name, size, digest


def check_asset(url, expected_size, expected_digest, opener=urllib.request.urlopen):
    """Stream one asset and report what actually arrived."""
    digest = hashlib.sha256()
    received = 0
    try:
        with opener(url, timeout=TIMEOUT) as response:
            status = getattr(response, "status", None) or response.getcode()
            if status != 200:
                return {"status": status, "ok": False, "bytes": 0, "sha256": None,
                        "reason": "the download did not return 200"}
            while True:
                block = response.read(CHUNK)
                if not block:
                    break
                received += len(block)
                if received > MAX_BYTES:
                    return {"status": status, "ok": False, "bytes": received, "sha256": None,
                            "reason": "the download exceeded the size limit"}
                digest.update(block)
    except urllib.error.HTTPError as exc:
        return {"status": exc.code, "ok": False, "bytes": 0, "sha256": None,
                "reason": "the download failed with HTTP {}".format(exc.code)}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return {"status": None, "ok": False, "bytes": 0, "sha256": None,
                "reason": "the download failed: {}".format(type(exc).__name__)}
    actual = digest.hexdigest()
    if received != expected_size:
        return {"status": 200, "ok": False, "bytes": received, "sha256": actual,
                "reason": "expected {} byte(s), received {}".format(expected_size, received)}
    if expected_digest and actual != expected_digest:
        return {"status": 200, "ok": False, "bytes": received, "sha256": actual,
                "reason": "the SHA-256 does not match the published hash"}
    return {"status": 200, "ok": True, "bytes": received, "sha256": actual, "reason": ""}


def verify(repo, tag, expectations, opener=urllib.request.urlopen):
    """Verify every expectation and return one report."""
    if not isinstance(expectations, (list, tuple)) or not expectations:
        raise ValueError("at least one asset expectation is required")
    results = []
    for item in expectations:
        name, size, digest = parse_expectation(item)
        url = asset_url(repo, tag, name)
        outcome = check_asset(url, size, digest, opener=opener)
        outcome.update({"name": name, "url": url})
        results.append(outcome)
    return {"repo": repo, "tag": tag, "ok": all(item["ok"] for item in results),
            "assets": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify published release assets download")
    parser.add_argument("--repo", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--expect", action="append", default=[], required=True)
    parser.add_argument("--output", default="")
    arguments = parser.parse_args(argv)
    try:
        report = verify(arguments.repo, arguments.tag, arguments.expect)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 2
    text = json.dumps(report, indent=2, sort_keys=True)
    if arguments.output:
        with open(arguments.output, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    print(text)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
