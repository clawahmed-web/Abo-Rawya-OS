#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
javac -d "$tmp" tests/java/HelloRawya.java
jar --create --file "$tmp/rawya.jar" --main-class HelloRawya -C "$tmp" HelloRawya.class
PYTHONPATH=config/includes.chroot/usr/lib/abo-rawya python3 - "$tmp/rawya.jar" <<'PY'
from launch_plan import plan
import subprocess,sys
p=plan(sys.argv[1])
assert subprocess.check_output([p.executable,*p.args],text=True).strip()=="RAWYA_JAVA_READY"
print("PASS: executable Java fixture")
PY
