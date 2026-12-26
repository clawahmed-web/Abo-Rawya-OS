#!/bin/sh
# Make the KDE panel thin and out of the way, once.
#
# The floating Abo Rawya bubble is the top bar of this desktop, so the stock
# panel must not sit there full height. It stays available (auto-hide) so the
# user is never left without a launcher, and it keeps our colours from the
# colour scheme. Nothing is removed, and a session where the shell cannot be
# scripted simply keeps its panel as it was.

set -u
state="${XDG_STATE_HOME:-$HOME/.local/state}/abo-rawya"
marker="$state/panel.done"

[ -e "$marker" ] && exit 0
mkdir -p "$state" 2>/dev/null || exit 0

script='try { var bars = panels(); for (var i = 0; i < bars.length; i++) { bars[i].height = 28; bars[i].hiding = "autohide"; } } catch (e) {}'
for bus in qdbus6 qdbus; do
    if command -v "$bus" >/dev/null 2>&1; then
        "$bus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$script" >/dev/null 2>&1 || true
        break
    fi
done

: > "$marker" 2>/dev/null || true
exit 0
