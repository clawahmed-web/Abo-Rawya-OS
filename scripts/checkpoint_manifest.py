"""Build or verify a checkpoint artifact manifest. Does not certify boot or hardware."""
import argparse
import hashlib
import json
import re
from pathlib import Path

REQUIRED = ("SHA256SUMS", "source-commit.txt", "live-payload.json", "requested-packages.txt", "live-files.txt")


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def inspect(directory, expected_sha):
    root=Path(directory)
    if not re.fullmatch(r"[0-9a-f]{40}",expected_sha):
        raise ValueError("Expected full source commit SHA")
    if (root/"source-commit.txt").read_text().strip()!=expected_sha:
        raise ValueError("Source commit mismatch")
    images=list(root.glob("*.iso"))
    if len(images)!=1:raise ValueError("Expected exactly one ISO")
    iso=images[0]
    files={}
    for name in (*REQUIRED,iso.name):
        path=root/name
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError("Missing or invalid artifact: "+name)
        files[name]={"bytes":path.stat().st_size,"sha256":digest(path)}
    checksum=(root/"SHA256SUMS").read_text().strip()
    if checksum not in (files[iso.name]["sha256"]+"  "+iso.name,files[iso.name]["sha256"]+" *"+iso.name):
        raise ValueError("ISO checksum mismatch")
    payload=json.loads((root/"live-payload.json").read_text())
    if not payload.get("verified_files") or not payload.get("requested_installed"):
        raise ValueError("Missing payload inspection evidence")
    return {"schema":1,"source_commit":expected_sha,"iso":iso.name,
            "status":"build-verified-only","files":files}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("expected_sha")
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    manifest=args.directory/"checkpoint-manifest.json"
    report=inspect(args.directory,args.expected_sha)
    if args.verify:
        if json.loads(manifest.read_text())!=report:
            raise ValueError("Checkpoint manifest mismatch")
    else:
        manifest.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print("PASS: checkpoint source, ISO checksum and evidence manifest verified; boot not certified")


if __name__=="__main__":main()
