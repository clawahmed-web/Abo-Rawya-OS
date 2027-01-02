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
      python3 "$(dirname "${BASH_SOURCE[0]}")/live_desktop_capture.py" "$tmp/qmp.sock" "$evidence"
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
