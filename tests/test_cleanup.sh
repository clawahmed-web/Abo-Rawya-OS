#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/lib/cleanup.sh"
tmp="$(mktemp -d)"
mkdir -p "$tmp/live/nested"
touch "$tmp/live/nested/test"
chmod 0555 "$tmp/live" "$tmp/live/nested"
rawya_remove_temp "$tmp"
[[ ! -e "$tmp" ]]
if rawya_remove_temp "${TMPDIR:-/tmp}"; then echo 'Unsafe root accepted'; exit 1; fi
echo 'PASS: read-only extraction cleanup and root guard'
