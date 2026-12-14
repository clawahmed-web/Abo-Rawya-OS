#!/usr/bin/env bash
set -euo pipefail
apk="$(realpath "${1:?signed Rawya fixture APK required}")"
mode="${2:?explicit mode: emulator or waydroid}"
test -n "${ANDROID_SERIAL:-}" || { echo "Set ANDROID_SERIAL to the explicitly selected fixture device" >&2; exit 2; }
adb get-state | grep -Fx device
case "$mode" in
    emulator) [[ "$ANDROID_SERIAL" == emulator-* ]]; adb install -r "$apk";;
    waydroid)
        waydroid status | tee /tmp/rawya-waydroid-status.txt
        grep -Ei '^Session:[[:space:]]*RUNNING[[:space:]]*$' /tmp/rawya-waydroid-status.txt
        grep -Ei '^Container:[[:space:]]*RUNNING[[:space:]]*$' /tmp/rawya-waydroid-status.txt
        waydroid app install "$apk"
        ;;
    *) echo "Unsupported test mode" >&2; exit 2;;
esac
# Only the self-authored fixture is expected; do not install commercial games here.
adb shell pm path org.aborawya.fixture | grep '^package:'
adb shell am force-stop org.aborawya.fixture
if [[ "$mode" == waydroid ]]; then
    waydroid app launch org.aborawya.fixture
else
    adb shell am start -W -n org.aborawya.fixture/.MainActivity
fi
for attempt in $(seq 1 20); do
    pid="$(adb shell pidof -s org.aborawya.fixture | tr -d '\r' || true)"
    if [[ "$pid" =~ ^[0-9]+$ ]] && adb logcat -d --pid="$pid" -s RawyaFixture:I '*:S' | grep 'RAWYA_ANDROID_ACTIVITY_READY'; then
        echo "PASS: real APK installed and activity executed ($mode)"
        exit 0
    fi
    sleep 1
done
echo "Android activity marker missing" >&2
exit 1
