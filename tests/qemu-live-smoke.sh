#!/usr/bin/env bash
set -euo pipefail
mode="${2:-userspace}"
case "$mode" in userspace) marker='Reached target.*(Multi-User System|Graphical Interface)|Debian GNU/Linux.*ttyS0'; extra='';; desktop) marker='RAWYA_GUI_READY session='; extra='rawya.gui_probe=1';; *) echo 'Invalid test mode' >&2; exit 2;; esac
artifact_dir="$(realpath "${1:-artifacts}")"
mkdir -p boot-evidence
evidence="$(realpath boot-evidence)"
(cd "$artifact_dir" && sha256sum -c SHA256SUMS)
shopt -s nullglob
isos=("$artifact_dir"/*.iso)
[[ ${#isos[@]} -eq 1 ]] || { echo "Expected one ISO" >&2; exit 1; }
iso="${isos[0]}"
source "$(dirname "${BASH_SOURCE[0]}")/lib/cleanup.sh"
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
qemu-system-x86_64 -accel "$accel" -m 4096 -smp 2 -display none -monitor none \
  -serial "file:$evidence/serial.log" -no-reboot -nic none \
  -cdrom "$iso" -kernel "${kernels[0]}" -initrd "${initrds[0]}" \
  -append "boot=live components console=ttyS0 systemd.show_status=1 systemd.log_target=console $extra" \
  >"$evidence/qemu.log" 2>&1 &
pid=$!
for ((i=0;i<180;i++)); do
  if [[ -f "$evidence/serial.log" ]] && grep -Eq "$marker" "$evidence/serial.log"; then
    echo 'PASS: readiness marker observed' | tee "$evidence/result.txt"
    exit 0
  fi
  if ! kill -0 "$pid" 2>/dev/null; then echo 'FAIL: QEMU exited early' | tee "$evidence/result.txt"; exit 1; fi
  sleep 5
done
echo 'FAIL: no requested readiness marker within timeout' | tee "$evidence/result.txt"
exit 1
