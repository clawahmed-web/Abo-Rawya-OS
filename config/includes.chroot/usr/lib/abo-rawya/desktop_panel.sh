#!/bin/sh
set -u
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
