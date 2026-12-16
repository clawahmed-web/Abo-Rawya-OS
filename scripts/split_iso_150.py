"""Split the original verified checkpoint ISO without modifying its bytes."""
import hashlib
import json
import sys
from pathlib import Path

CHUNK=200*1024*1024
source=Path(sys.argv[1])
out=Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=False)
images=list(source.glob("*.iso"))
if len(images)!=1:
    raise ValueError("Expected exactly one checkpoint ISO")
iso=images[0]
original=json.loads((source/"checkpoint-manifest.json").read_text())
expected=original["files"][iso.name]["sha256"]
whole=hashlib.sha256()
parts=[]
with iso.open("rb") as stream:
    while block:=stream.read(CHUNK):
        name=f"AboRawya-150.iso.part{len(parts)+1:02d}"
        (out/name).write_bytes(block)
        whole.update(block)
        parts.append({"name":name,"bytes":len(block),"sha256":hashlib.sha256(block).hexdigest()})
if whole.hexdigest()!=expected:
    raise ValueError("ISO hash mismatch")
# Independently re-read every generated part, verifying its order and exact bytes.
joined=hashlib.sha256()
for part in parts:
    data=(out/part["name"]).read_bytes()
    assert len(data)==part["bytes"] and hashlib.sha256(data).hexdigest()==part["sha256"]
    joined.update(data)
assert joined.hexdigest()==expected
(out/"manifest.json").write_text(json.dumps({"source_commit":original["source_commit"],"iso":"AboRawya-150.iso","bytes":iso.stat().st_size,"sha256":expected,"parts":parts},indent=2)+"\n")
print(f"PASS: {len(parts)} independently checked parts reproduce the verified ISO {expected}")
