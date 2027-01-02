#!/bin/sh
set -u
# Who this is, where it looked, and as which user - printed before anything else
# happens. A script that exits without a word cannot be told apart from one that
# never started, and that cost four ISO builds of looking in the wrong place.
printf 'Abo Rawya wallpaper: started as %s HOME=%s script=%s\n' "$(id -un)" "${HOME:-<unset>}" "$0" >&2
. "${0%/*}/desktop_apply.sh"
enrolled="$HOME/.local/state/abo-rawya/desktop-defaults.pending"
if [ ! -f "$enrolled" ]; then
    printf 'Abo Rawya wallpaper: no enrollment file at %s (found=no user=%s HOME=%s script=%s); nothing to do.\n' \
        "$enrolled" "$(id -un)" "${HOME:-<unset>}" "$0" >&2
    exit 0
fi
if [ ! -r /usr/share/wallpapers/AboRawyaAurora/contents/images/1920x1080.svg ]; then
    printf '%s\n' 'Abo Rawya wallpaper: the bundled image is missing or unreadable.' >&2
    exit 1
fi
apply_plasma_default wallpaper '
    const desktopsList = desktops();
    const image = "file:///usr/share/wallpapers/AboRawyaAurora/contents/images/1920x1080.svg";
    if (!desktopsList.length) {
        print("RAWYA_WAIT");
    } else {
        for (const desktop of desktopsList) {
            desktop.wallpaperPlugin = "org.kde.image";
            desktop.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
            desktop.writeConfig("Image", image);
            if (desktop.wallpaperPlugin !== "org.kde.image" || desktop.readConfig("Image", "") !== image)
                throw new Error("Aurora wallpaper setting did not stick");
        }
        print("RAWYA_APPLIED");
    }'
