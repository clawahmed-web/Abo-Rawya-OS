#!/usr/bin/env bash
set -euo pipefail
apk="$(realpath "${1:?signed Rawya fixture APK required}")"
mode="${2:?explicit mode: emulator or waydroid}"
case "$mode" in
    emulator) adb get-state | grep -Fx device; adb install -r "$apk";;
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
adb logcat -c
if [[ "$mode" == waydroid ]]; then
    waydroid app launch org.aborawya.fixture
else
    adb shell am start -W -n org.aborawya.fixture/.MainActivity
fi
for attempt in $(seq 1 20); do
    if adb logcat -d -s RawyaFixture:I '*:S' | grep 'RAWYA_ANDROID_ACTIVITY_READY'; then
        echo "PASS: real APK installed and activity executed ($mode)"
        exit 0
    fi
    sleep 1
done
echo "Android activity marker missing" >&2
exit 1
