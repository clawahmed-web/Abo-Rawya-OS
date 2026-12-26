#!/bin/sh
# Put the Abo Rawya wallpaper on the KDE desktop, once.
#
# The wallpaper is installed in the image but Plasma starts with its own, so the
# first session looks like stock KDE. This applies ours and then leaves the
# desktop alone so the user's own choice sticks. Every step is optional: a
# missing tool is skipped and nothing breaks.

set -u
state="${XDG_STATE_HOME:-$HOME/.local/state}/abo-rawya"
marker="$state/wallpaper.done"
wallpaper="/usr/share/wallpapers/AboRawyaAurora/contents/images/1920x1080.svg"

[ -e "$marker" ] && exit 0
[ -f "$wallpaper" ] || exit 0
mkdir -p "$state" 2>/dev/null || exit 0

if command -v plasma-apply-wallpaperimage >/dev/null 2>&1; then
    plasma-apply-wallpaperimage "$wallpaper" >/dev/null 2>&1 || true
fi

# Older and newer Plasma expose the scripted shell differently; try both.
script='try { var list = desktops(); for (var i = 0; i < list.length; i++) { list[i].wallpaperPlugin = "org.kde.image"; list[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"]; list[i].writeConfig("Image", "file:///usr/share/wallpapers/AboRawyaAurora/contents/images/1920x1080.svg"); } } catch (e) {}'
for bus in qdbus6 qdbus; do
    if command -v "$bus" >/dev/null 2>&1; then
        "$bus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$script" >/dev/null 2>&1 || true
        break
    fi
done

: > "$marker" 2>/dev/null || true
exit 0
