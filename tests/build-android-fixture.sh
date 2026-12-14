#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(realpath -m "${1:?output APK path required}")"
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
test -d "$sdk/platforms"
platform="$sdk/platforms/android-35/android.jar"
test -f "$platform"
tools="$(find "$sdk/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"
for tool in aapt d8 zipalign apksigner; do test -x "$tools/$tool"; done
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/classes" "$tmp/dex" "$(dirname "$out")"
javac --release 8 -cp "$platform" -d "$tmp/classes" tests/android-fixture/MainActivity.java
"$tools/d8" --min-api 23 --lib "$platform" --output "$tmp/dex" "$tmp/classes/org/aborawya/fixture/MainActivity.class"
"$tools/aapt" package -f -M tests/android-fixture/AndroidManifest.xml -I "$platform" -F "$tmp/unsigned.apk"
(cd "$tmp/dex" && zip -q "$tmp/unsigned.apk" classes.dex)
"$tools/zipalign" -f 4 "$tmp/unsigned.apk" "$tmp/aligned.apk"
keytool -genkeypair -keystore "$tmp/fixture.jks" -storepass fixturetest -keypass fixturetest -alias fixture -dname 'CN=Rawya Test Fixture' -keyalg RSA -keysize 2048 -validity 30 >/dev/null 2>&1
"$tools/apksigner" sign --ks "$tmp/fixture.jks" --ks-pass pass:fixturetest --key-pass pass:fixturetest --out "$out" "$tmp/aligned.apk"
"$tools/apksigner" verify "$out"
PYTHONPATH="config/includes.chroot/usr/lib/abo-rawya" PATH="$tools:$PATH" python3 - "$out" <<'PY'
import sys
from android_review import review_apk
from apk_signature import verify
assert review_apk(sys.argv[1]).dex==1
assert verify(sys.argv[1]).state=="verified"
print("PASS: real signed Android APK reviewed and cryptographically verified")
PY
