#!/bin/sh
set -u
# Glass panel.
#
# Plasma stores a panel's opacity in its application config, under
# [PlasmaViews][Panel <id>], key panelOpacity: 0 adaptive, 1 opaque,
# 2 translucent. The running panel only reads it when it is created, so the
# value is written first and then applied with a single plasmashell restart,
# once per profile.
#
# KWin blurs whatever sits behind a translucent panel, so the panel reads as
# glass rather than as a flat colour. If no compositor is running the panel
# keeps a solid background, which is the readable outcome rather than a
# see-through one.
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

# Apply it: one restart, then wait for the shell to come back. The session
# keeps running either way.
if command -v kquitapp6 >/dev/null 2>&1; then
    kquitapp6 plasmashell >/dev/null 2>&1 || true
    attempt=0
    while [ "$attempt" -lt 20 ]; do
        if pgrep -x plasmashell >/dev/null 2>&1; then
            exit 0
        fi
        attempt=$((attempt + 1))
        [ "$attempt" -eq 3 ] && { plasmashell >/dev/null 2>&1 & }
        sleep 1
    done
fi
exit 0
