# Progress
- Patch 001: Debian live-build scaffold; static validation passed in CI.
- Patch 002: ISO build workflow and checksum publication; run 49324705849 passed setup and static validation, image build in progress when checked.
- Patch 003: separate QEMU smoke workflow consumes the successful ISO artifact, verifies checksum, extracts its live kernel/initrd, and checks serial output for userspace readiness. Boot evidence uploaded even on failure. Remote QEMU execution pending. Direct kernel boot is not proof of BIOS/UEFI bootloader or graphical desktop readiness.
- Next: inspect build and smoke results, fix actual failures, test ISO bootloader and graphical session.
