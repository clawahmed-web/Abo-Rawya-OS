# Progress
- Patch 001: Debian live-build scaffold; static validation passed in CI.
- Patch 002: ISO build workflow and checksum publication; run 49324705849 still building when checked.
- Patch 003: QEMU direct-kernel live userspace smoke workflow; execution pending ISO.
- Patch 004: independent BIOS/UEFI firmware boot capture workflow; verifies ISO checksum, boots without direct kernel injection, captures QMP screenshots at multiple intervals; three unit tests added. Evidence capture is not a verified bootloader or desktop pass. CI pending ISO.
- Next: review build and QEMU evidence; graphical readiness and desktop tests, branding. Fix actual failures before release.
