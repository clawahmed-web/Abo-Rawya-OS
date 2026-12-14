#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v lb >/dev/null || { echo 'Install live-build on a dedicated Debian build VM'; exit 1; }
[[ $(id -u) -eq 0 ]] || { echo 'Run as root in dedicated build VM'; exit 1; }
lb config --mode debian --distribution trixie --architectures amd64 --binary-images iso-hybrid --bootappend-live 'boot=live components quiet splash' --archive-areas 'main contrib non-free-firmware'
lb build
