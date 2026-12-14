#!/usr/bin/env bash
# Require a real systemd target or a serial login banner. Match both derivative and upstream.
rawya_boot_ready() {
  local mode="$1" log="$2"
  [[ -f "$log" ]] || return 1
  case "$mode" in
    userspace)
      LC_ALL=C sed -E $'s/\x1b\\[[0-?]*[ -\/]*[@-~]//g' "$log" | grep -E 'Reached target (multi-user\.target|graphical\.target|Multi-User System|Graphical Interface)([ .]|$)|^(Abo Rawya OS|Debian GNU/Linux)[^[:cntrl:]]* ttyS0[[:space:]]*$' >/dev/null
      ;;
    desktop)
      grep -E 'RAWYA_GUI_READY session=[^[:space:]]+ type=(wayland|x11)([[:space:]]|$)' "$log" >/dev/null
      ;;
    *) return 2;;
  esac
}
