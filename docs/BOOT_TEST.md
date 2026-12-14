# Boot verification
The smoke test uses the ISO's own kernel/initrd and ISO media with no writable virtual disk or network. It runs via QEMU KVM when available, otherwise TCG. It checks userspace startup, not bootloader paths or desktop functionality. BIOS/UEFI boot and KDE interaction require separate gates.
Manual workflow dispatch accepts the successful ISO build run ID. Use only artifacts produced by this repository; verify SHA256SUMS. See uploaded serial logs for actual evidence.
