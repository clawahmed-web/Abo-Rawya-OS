#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash -n scripts/build.sh
test -s config/package-lists/rawya.list.chroot
for pkg in task-kde-desktop live-boot live-config network-manager; do
  grep -Fxq "$pkg" config/package-lists/rawya.list.chroot
done
echo "Static scaffold validation passed."
