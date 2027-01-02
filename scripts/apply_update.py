#!/usr/bin/env python3
"""Run a planned update on this machine, on the owner's word, and nothing else.

This is the real entry point for `update_run`: the owner runs it, it asks
`update_transaction` whether the update may start, `self_update_gate` whether his word
names the version, and only then does `update_run` move a file. The marker is written
by that run before the first file moves, which is what the login reads afterwards.

It refuses without a root, a package, a snapshot and the owner's word. The signature of
the manifest belongs to the release path and is not checked here.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))

import self_update_gate  # noqa: E402
import update_run  # noqa: E402
import update_transaction  # noqa: E402


def _read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _package(folder):
    """Every file in the package folder, by its path inside the root."""
    base = Path(folder)
    files = {}
    for found in sorted(base.rglob("*")):
        if found.is_file():
            files[str(found.relative_to(base))] = found.read_bytes()
    return files


def _disk(root, manifest):
    """What is on disk now for every path the manifest names, as update_manifest wants."""
    actual = {}
    for item in manifest:
        target = Path(root) / str(item.get("path") or "")
        if target.is_file():
            data = target.read_bytes()
            actual[item["path"]] = {"size": len(data),
                                    "sha256": hashlib.sha256(data).hexdigest()}
    return actual


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run a planned update on the owner's word.")
    parser.add_argument("--manifest", required=True, help="JSON with version and files")
    parser.add_argument("--package", required=True, help="folder holding the new files")
    parser.add_argument("--root", required=True, help="where the files live")
    parser.add_argument("--current", required=True, help="version running now")
    parser.add_argument("--snapshot", required=True, help="JSON snapshot record")
    parser.add_argument("--free-mb", type=int, required=True)
    parser.add_argument("--needed-mb", type=int, required=True)
    parser.add_argument("--word", required=True, help="the owner's word, naming the version")
    parser.add_argument("--config-home", default=None, help="where the marker is written")
    parser.add_argument("--post-check", default=None, help="command whose exit 0 is the check")
    args = parser.parse_args(argv)

    manifest = _read_json(args.manifest)
    snapshot = _read_json(args.snapshot)
    target = manifest.get("version")
    files = _package(args.package)

    planned = update_transaction.plan(args.current, target, manifest.get("files"), snapshot,
                                      args.free_mb, args.needed_mb, running=False)
    print(update_transaction.describe(planned))
    if not planned.get("allowed"):
        return 2

    word = self_update_gate.gate({"version": target, "owner_word": args.word,
                                  "current": args.current})
    print(word["line"])
    if not word.get("allowed"):
        return 3

    post_check = None
    if args.post_check:
        def post_check():
            import subprocess
            done = subprocess.run(args.post_check, shell=True)
            return {"ok": done.returncode == 0, "code": done.returncode}

    answer = update_run.run({"allowed": True, "from": args.current, "version": target},
                            files, args.root, snapshot, manifest.get("files"),
                            post_check=post_check, config_home=args.config_home)
    print(update_run.describe(answer))
    return 0 if answer["state"] == update_run.DONE else 4


if __name__ == "__main__":
    raise SystemExit(main())
