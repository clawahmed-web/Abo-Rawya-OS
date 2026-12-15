#!/usr/bin/env bash
set -euo pipefail
iso=$(realpath "$1")
out="$PWD/windows-boot-evidence"
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'if [ -n "${vm:-}" ]; then kill "$vm" 2>/dev/null || true; wait "$vm" 2>/dev/null || true; fi; if [ -n "${tpm:-}" ]; then kill "$tpm" 2>/dev/null || true; wait "$tpm" 2>/dev/null || true; fi; rm -rf "$tmp"' EXIT
mkdir "$tmp/tpm"
swtpm socket --tpm2 --tpmstate dir="$tmp/tpm" --ctrl type=unixio,path="$tmp/tpm.sock" >"$out/swtpm.log" 2>&1 &
tpm=$!
for i in $(seq 1 50); do [ -S "$tmp/tpm.sock" ] && break; sleep .1; done
test -S "$tmp/tpm.sock"
cp /usr/share/OVMF/OVMF_VARS_4M.ms.fd "$tmp/vars.fd"
qemu-img create -f qcow2 "$tmp/disk.qcow2" 64G
accel=tcg
cpu=max
if [ -r /dev/kvm ] && [ -w /dev/kvm ]; then
    accel=kvm
    cpu=host
fi
printf 'Acceleration: %s\n' "$accel" | tee "$out/acceleration.txt"
qemu-system-x86_64 -machine q35,smm=on,accel="$accel" -cpu "$cpu" -smp 2 -m 4096 -global driver=cfi.pflash01,property=secure,value=on -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd -drive if=pflash,format=raw,file="$tmp/vars.fd" -drive file="$tmp/disk.qcow2",format=qcow2,if=ide -drive file="$iso",media=cdrom,readonly=on -boot order=d,menu=off -chardev socket,id=chrtpm,path="$tmp/tpm.sock" -tpmdev emulator,id=tpm0,chardev=chrtpm -device tpm-crb,tpmdev=tpm0 -vga std -display none -nic none -qmp unix:"$tmp/qmp.sock",server=on,wait=off >"$out/qemu.log" 2>&1 &
vm=$!
python3 tests/windows_boot_capture.py "$tmp/qmp.sock" "$out"
