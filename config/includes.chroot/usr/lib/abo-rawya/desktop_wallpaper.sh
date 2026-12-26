#!/bin/sh
set -u
. "${0%/*}/desktop_apply.sh"
[ -f "$HOME/.local/state/abo-rawya/desktop-defaults.pending" ] || exit 0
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
