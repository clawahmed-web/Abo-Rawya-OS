#!/bin/sh
set -u
# Glass panel.
#
# Plasma stores a panel's opacity in its application config, under
# [PlasmaViews][Panel <id>], key panelOpacity: 0 adaptive, 1 opaque,
# 2 translucent. The running panel only reads it when it is created, so the
# value is written for the next session and nothing is restarted.
#
# An earlier version quit plasmashell to apply it immediately. That left the
# session with no desktop at all: the shell did not come back, so there was no
# wallpaper and no panel, only the autostart applications. A setting that
# applies at next login is worth far more than a desktop that disappears.
state="${XDG_STATE_HOME:-$HOME/.local/state}/abo-rawya"
marker="$state/panel-glass.done"
config="${XDG_CONFIG_HOME:-$HOME/.config}/plasma-org.kde.plasma.desktop-appletsrc"

[ -f "$marker" ] && exit 0
[ -f "$config" ] || exit 0

writer=""
for candidate in kwriteconfig6 kwriteconfig5; do
    command -v "$candidate" >/dev/null 2>&1 && writer="$candidate" && break
done
[ -n "$writer" ] || exit 0

ids=$(awk '/^\[Containments\]\[[0-9]+\]$/ {match($0, /[0-9]+/); id=substr($0, RSTART, RLENGTH)}
           /^plugin=org\.kde\.panel$/ {print id}' "$config" | sort -u)
[ -n "$ids" ] || exit 0

applied=""
for id in $ids; do
    "$writer" --file "$(basename "$config")" --group PlasmaViews \
        --group "Panel $id" --key panelOpacity 2 >/dev/null 2>&1 || continue
    applied="$applied $id"
done
[ -n "$applied" ] || exit 0

mkdir -p "$state" 2>/dev/null || true
(umask 077; : > "$marker") 2>/dev/null || true
exit 0
