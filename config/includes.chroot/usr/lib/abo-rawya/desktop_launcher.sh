#!/bin/sh
set -u
# Who this is, where it looked, and as which user - printed before anything else
# happens. A script that exits without a word cannot be told apart from one that
# never started, and that cost four ISO builds of looking in the wrong place.
printf 'Abo Rawya launcher: started as %s HOME=%s script=%s\n' "$(id -un)" "${HOME:-<unset>}" "$0" >&2
. "${0%/*}/desktop_apply.sh"
enrolled="$HOME/.local/state/abo-rawya/desktop-defaults.pending"
if [ ! -f "$enrolled" ]; then
    printf 'Abo Rawya launcher: no enrollment file at %s (found=no user=%s HOME=%s script=%s); nothing to do.\n' \
        "$enrolled" "$(id -un)" "${HOME:-<unset>}" "$0" >&2
    exit 0
fi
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
