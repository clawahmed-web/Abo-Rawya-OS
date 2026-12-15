set -euo pipefail
mkdir -p enforcement-evidence
out="$PWD/enforcement-evidence"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
gcc -I/usr/include/efi -I/usr/include/efi/x86_64 -fpic -fshort-wchar -mno-red-zone -fno-stack-protector -DEFI_FUNCTION_WRAPPER -c tests/secure_boot_probe.c -o "$tmp/probe.o"
ld -nostdlib -znocombreloc -T /usr/lib/elf_x86_64_efi.lds -shared -Bsymbolic /usr/lib/crt0-efi-x86_64.o "$tmp/probe.o" -L/usr/lib -lefi -lgnuefi -o "$tmp/probe.so"
objcopy -j .text -j .sdata -j .data -j .dynamic -j .dynsym -j .rel -j .rela -j .reloc --target=efi-app-x86_64 "$tmp/probe.so" "$tmp/unsigned.efi"
openssl req -new -x509 -newkey rsa:2048 -nodes -subj /CN=Rawya-CI-only/ -keyout "$tmp/key.pem" -out "$tmp/cert.pem" -days 1
sbsign --key "$tmp/key.pem" --cert "$tmp/cert.pem" --output "$tmp/signed.efi" "$tmp/unsigned.efi"
sbverify --cert "$tmp/cert.pem" "$tmp/signed.efi" > "$out/signature.log"
virt-fw-vars --input /usr/share/OVMF/OVMF_VARS_4M.fd --output "$tmp/enrolled.fd" --set-pk 11111111-1111-1111-1111-111111111111 "$tmp/cert.pem" --add-db 11111111-1111-1111-1111-111111111111 "$tmp/cert.pem" --secure-boot
gcc -I/usr/include/efi -I/usr/include/efi/x86_64 -fpic -fshort-wchar -mno-red-zone -fno-stack-protector -DEFI_FUNCTION_WRAPPER -c tests/secure_boot_loader.c -o "$tmp/loader.o"
ld -nostdlib -znocombreloc -T /usr/lib/elf_x86_64_efi.lds -shared -Bsymbolic /usr/lib/crt0-efi-x86_64.o "$tmp/loader.o" -L/usr/lib -lefi -lgnuefi -o "$tmp/loader.so"
objcopy -j .text -j .sdata -j .data -j .dynamic -j .dynsym -j .rel -j .rela -j .reloc --target=efi-app-x86_64 "$tmp/loader.so" "$tmp/loader.efi"
sbsign --key "$tmp/key.pem" --cert "$tmp/cert.pem" --output "$tmp/rejection.efi" "$tmp/loader.efi"
for variant in signed rejection; do
  mkdir -p "$tmp/$variant/EFI/BOOT"
  cp "$tmp/$variant.efi" "$tmp/$variant/EFI/BOOT/BOOTX64.EFI"
  cp "$tmp/unsigned.efi" "$tmp/$variant/EFI/BOOT/UNSIGNED.EFI"
  cp "$tmp/signed.efi" "$tmp/$variant/EFI/BOOT/SIGNED.EFI"
  cp "$tmp/enrolled.fd" "$tmp/$variant.fd"
  set +e
  timeout 60 qemu-system-x86_64 -machine q35,smm=on,accel=tcg -m 512 -global driver=cfi.pflash01,property=secure,value=on -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.secboot.fd -drive if=pflash,format=raw,file="$tmp/$variant.fd" -drive format=raw,file=fat:rw:"$tmp/$variant" -device isa-debug-exit,iobase=0xf4,iosize=4 -display none -serial stdio -nic none -no-reboot > "$out/$variant.log" 2>&1
  rc=$?
  set -e
  echo "$variant exit=$rc" | tee -a "$out/results.txt"
  case "$rc" in 97) echo HandleProtocol_failed;; 99) echo FileDevicePath_failed;; 101) echo EFI_ACCESS_DENIED;; 103) echo EFI_NOT_FOUND;; 105) echo unexpected_EFI_SUCCESS;; 107) echo other_EFI_error;; esac | tee -a "$out/results.txt"
  if [ "$variant" = signed ]; then test "$rc" = 85; else
    case "$rc" in 87) echo EFI_SECURITY_VIOLATION;; 101) echo EFI_ACCESS_DENIED;; *) exit 1;; esac | tee -a "$out/results.txt"
  fi
done
