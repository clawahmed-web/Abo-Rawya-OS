#!/bin/sh
set -u
. "${0%/*}/desktop_apply.sh"
[ -f "$HOME/.local/state/abo-rawya/desktop-defaults.pending" ] || exit 0
if [ ! -r /usr/share/pixmaps/abo-rawya.svg ]; then
    printf '%s\n' 'Abo Rawya launcher: the original logo is missing or unreadable.' >&2
    exit 1
fi
apply_plasma_default launcher '
    const bars = panels();
    if (!bars.length) {
        print("RAWYA_WAIT");
    } else if (bars.length !== 1 || bars[0].location !== "bottom") {
        throw new Error("Not a single bottom panel; keeping the launcher unchanged");
    } else if (!bars[0].widgetIds.length) {
        print("RAWYA_WAIT");
    } else {
        const matches = bars[0].widgets("org.kde.plasma.kickoff");
        if (matches.length !== 1)
            throw new Error("Not a single standard Kickoff launcher; keeping it unchanged");
        const launcher = matches[0];
        launcher.currentConfigGroup = ["General"];
        const icon = launcher.readConfig("icon", "start-here-kde-symbolic");
        const label = launcher.readConfig("menuLabel", "");
        const brandIcon = "/usr/share/pixmaps/abo-rawya.svg";
        const brandLabel = "Abo Rawya";
        try {
            launcher.writeConfig("icon", brandIcon);
            launcher.writeConfig("menuLabel", brandLabel);
            launcher.reloadConfig();
            if (launcher.readConfig("icon", "") !== brandIcon || launcher.readConfig("menuLabel", "") !== brandLabel)
                throw new Error("Launcher settings did not stick");
        } catch (err) {
            launcher.writeConfig("icon", icon);
            launcher.writeConfig("menuLabel", label);
            launcher.reloadConfig();
            throw err;
        }
        print("RAWYA_APPLIED");
    }'
