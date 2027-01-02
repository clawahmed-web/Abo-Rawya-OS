#!/bin/sh
set -u
# Who this is, where it looked, and as which user - printed before anything else
# happens. A script that exits without a word cannot be told apart from one that
# never started, and that cost four ISO builds of looking in the wrong place.
printf 'Abo Rawya panel: started as %s HOME=%s script=%s\n' "$(id -un)" "${HOME:-<unset>}" "$0" >&2
. "${0%/*}/desktop_apply.sh"
apply_plasma_default panel '
    const bars = panels();
    if (!bars.length) {
        print("RAWYA_WAIT");
    } else if (bars.length !== 1 || bars[0].location !== "bottom") {
        throw new Error("Not a single standard bottom panel; keeping it unchanged");
    } else {
        const bar = bars[0];
        const height = bar.height;
        const hiding = bar.hiding;
        try {
            bar.height = 28;
            bar.hiding = "autohide";
            if (bar.height !== 28 || bar.hiding !== "autohide")
                throw new Error("Panel settings did not stick");
        } catch (err) {
            bar.height = height;
            bar.hiding = hiding;
            throw err;
        }
        print("RAWYA_APPLIED");
    }'
