#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(realpath -m "${1:?evidence folder required}")"
mkdir -p "$out"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
x86_64-w64-mingw32-gcc -Wall -Wextra -Werror -O2 tests/windows-fixture/hello.c -o "$out/rawya-fixture.exe"
file "$out/rawya-fixture.exe" | tee "$out/file.txt"
wine --version | tee "$out/wine-version.txt"
export PYTHONPATH=config/includes.chroot/usr/lib/abo-rawya
export WINEDEBUG=-all
xvfb-run -a python3 - "$out/rawya-fixture.exe" "$tmp" <<'PY' | tee "$out/result.txt"
import os,subprocess,sys
from launch_plan import plan
from wine_prefix import prefix_for
p=plan(sys.argv[1])
env=dict(os.environ,WINEPREFIX=str(prefix_for(sys.argv[1],sys.argv[2])),WINEARCH="win64")
try:
    result=subprocess.run([p.executable,*p.args],env=env,capture_output=True,text=True,timeout=120)
    print(result.stdout)
    if result.stderr:print(result.stderr,file=sys.stderr)
    assert result.returncode==0, result.returncode
    assert "RAWYA_WINDOWS_X64_READY" in result.stdout
    print("PASS: actual Win64 PE ran through Rawya launch plan and Wine")
finally:
    subprocess.run(["wineserver","-k"],env=env,timeout=15,check=False)
PY
