#!/usr/bin/env bash
set -euo pipefail
mode="${2:-userspace}"
case "$mode" in userspace) extra='';; desktop) extra='rawya.gui_probe=1';; *) echo 'Invalid test mode' >&2; exit 2;; esac
artifact_dir="$(realpath "${1:-artifacts}")"
mkdir -p boot-evidence
rm -f boot-evidence/serial.log boot-evidence/result.txt \
  boot-evidence/desktop-early.ppm boot-evidence/desktop-early.json \
  boot-evidence/desktop-ready.ppm boot-evidence/desktop-ready.json
evidence="$(realpath boot-evidence)"
(cd "$artifact_dir" && sha256sum -c SHA256SUMS)
shopt -s nullglob
isos=("$artifact_dir"/*.iso)
[[ ${#isos[@]} -eq 1 ]] || { echo "Expected one ISO" >&2; exit 1; }
iso="${isos[0]}"
source "$(dirname "${BASH_SOURCE[0]}")/lib/cleanup.sh"
source "$(dirname "${BASH_SOURCE[0]}")/lib/boot-marker.sh"
tmp="$(mktemp -d)"
# Why no desktop was captured, in the guest's own words. A failed capture used to
# say only "no painted desktop", which is true and useless: the serial log already
# holds what the guest had on screen (the window dump lists the windows, the panel
# and whether the session is pure Wayland). Printing it here is the difference
# between a build that fails and a build that explains itself.
report_desktop_failure() {
  local evidence="$1" waited=0 limit="${RAWYA_DUMP_WAIT_SECONDS:-60}"
  # The dump takes its snapshots on its own schedule; give it a minute to have
  # written at least the first one before reading it. The wait is settable so a
  # test can ask for the report without spending that minute.
  while (( waited < limit )) && ! grep -q 'RAWYA_WINDOWS \[+30s\]' "$evidence/serial.log" 2>/dev/null; do
    sleep 5
    waited=$(( waited + 5 ))
  done
  echo '--- what the guest reported about its windows'
  grep 'RAWYA_WINDOWS' "$evidence/serial.log" 2>/dev/null | tail -60 || true
  if grep -q 'the session is pure Wayland' "$evidence/serial.log" 2>/dev/null; then
    echo '--- THE SESSION IS PURE WAYLAND: there is no X display, so a screendump'
    echo '--- cannot show the desktop this capture is looking for.'
  fi
  echo '--- the frames the capture judged'
  echo "early frame: $(cat "$evidence/desktop-early.json" 2>/dev/null || echo 'not readable')"
}

pid=""
cleanup() {
  if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  rawya_remove_temp "$tmp"
}
trap cleanup EXIT
xorriso -osirrox on -indev "$iso" -extract /live "$tmp/live" >"$evidence/extract.log" 2>&1
kernels=("$tmp/live"/vmlinuz*)
initrds=("$tmp/live"/initrd*)
[[ ${#kernels[@]} -ge 1 && ${#initrds[@]} -ge 1 ]] || { echo 'Missing live kernel/initrd' >&2; exit 1; }
accel=tcg
[[ -r /dev/kvm && -w /dev/kvm ]] && accel=kvm
capture_args=()
if [[ "$mode" == desktop ]]; then capture_args=(-qmp "unix:$tmp/qmp.sock,server=on,wait=off"); fi
qemu-system-x86_64 "${capture_args[@]}" -accel "$accel" -m 4096 -smp 2 -display none -monitor none \
  -serial "file:$evidence/serial.log" -no-reboot -nic none \
  -cdrom "$iso" -kernel "${kernels[0]}" -initrd "${initrds[0]}" \
  -append "boot=live components console=ttyS0 systemd.show_status=1 systemd.log_target=console $extra" \
  >"$evidence/qemu.log" 2>&1 &
pid=$!
for ((i=0;i<180;i++)); do
  if rawya_boot_ready "$mode" "$evidence/serial.log"; then
    if [[ "$mode" == desktop ]]; then
      # Two frames, not one. The marker only says plasmashell exists, so the
      # first screendump is often a window on a black screen; the capture keeps
      # that frame as evidence and waits for a frame whose edges carry the
      # wallpaper and the panel, and which is identical to the frame before it.
      # Waiting on the window dump instead would spend the budget on a fixed
      # sleep and risk a blanked screen; the frame is judged by its own content.
      if ! python3 "$(dirname "${BASH_SOURCE[0]}")/live_desktop_capture.py" "$tmp/qmp.sock" "$evidence"; then
        report_desktop_failure "$evidence"
        echo 'FAIL: no painted desktop was captured' | tee "$evidence/result.txt"
        exit 1
      fi
      # The dump's later snapshots are diagnostic only, so they must never
      # decide the result of the test.
      for ((j=0;j<60;j++)); do
        grep -q 'RAWYA_WINDOWS done' "$evidence/serial.log" && break
        sleep 5
      done || true
    fi
    echo 'PASS: readiness marker observed' | tee "$evidence/result.txt"
    exit 0
  fi
  if ! kill -0 "$pid" 2>/dev/null; then echo 'FAIL: QEMU exited early' | tee "$evidence/result.txt"; exit 1; fi
  sleep 5
done
echo 'FAIL: no requested readiness marker within timeout' | tee "$evidence/result.txt"
exit 1
