#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
probe="$PWD/config/includes.chroot/usr/local/libexec/rawya-gui-probe"
bash -n "$probe"
bash -n tests/qemu-live-smoke.sh
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/loginctl" <<'EOF'
#!/bin/bash
if [[ "$1" == list-sessions ]]; then printf '2 1000 live seat0\n'; exit 0; fi
case "$4" in
 Type) echo "${TEST_KIND:-wayland}";;
 Active) echo "${TEST_ACTIVE:-yes}";;
 User) echo 1000;;
 *) exit 1;;
esac
EOF
cat > "$tmp/pgrep" <<'EOF'
#!/bin/bash
[[ "${TEST_PLASMA:-yes}" == yes && "$*" == "-u 1000 -x plasmashell" ]]
EOF
chmod +x "$tmp/loginctl" "$tmp/pgrep"
export PATH="$tmp:$PATH"
bash "$probe" --once | grep -Fx 'RAWYA_GUI_READY session=2 type=wayland'
if TEST_KIND=tty bash "$probe" --once; then exit 1; fi
if TEST_ACTIVE=no bash "$probe" --once; then exit 1; fi
if TEST_PLASMA=no bash "$probe" --once; then exit 1; fi
echo 'PASS: four graphical probe cases'
