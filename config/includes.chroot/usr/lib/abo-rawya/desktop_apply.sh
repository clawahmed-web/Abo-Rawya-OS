# Shared by Abo Rawya desktop defaults. This runs in the user's session.
#
# Plasma answers before it has drawn anything: the desktop and the panel appear
# some seconds after plasmashell is up. Waiting eight seconds and giving up was
# how a live session ended up with a black background and no panel - and the
# failure said only "did not confirm the default", which names neither what was
# missing nor which of the four things went wrong.
#
# So the wait is a minute, and every way it can end says which one it was:
# plasmashell is not there, gdbus refused, Plasma answered but had no desktop,
# Plasma answered but had no panel, or the script itself threw.
RAWYA_PLASMA_WAIT_SECONDS="${RAWYA_PLASMA_WAIT_SECONDS:-60}"

apply_plasma_default() {
    component=$1
    script=$2
    state="${XDG_STATE_HOME:-$HOME/.local/state}/abo-rawya"
    enrolled="$HOME/.local/state/abo-rawya/desktop-defaults.pending"
    marker="$state/$component.done"
    # Leaving an existing profile alone is right; doing it silently is not. A live
    # session whose wallpaper and panel never appeared printed nothing at all, so
    # nobody could tell "not enrolled" from "already done" from "never ran".
    [ -f "$enrolled" ] || {
        printf '%s\n' "Abo Rawya $component: no enrollment file at $enrolled; profile left alone." >&2
        return 0
    }
    [ ! -f "$marker" ] || {
        printf '%s\n' "Abo Rawya $component: already done at $marker; nothing to do." >&2
        return 0
    }
    if ! bus=$(command -v gdbus); then
        printf '%s\n' "Abo Rawya $component: gdbus is not available; default not confirmed." >&2
        return 1
    fi
    # Which list the component waits for, so a failure can name it.
    case "$component" in
        wallpaper) waiting_for="a desktop (desktops() was empty)" ;;
        panel) waiting_for="a panel (panels() was empty)" ;;
        *) waiting_for="its containment" ;;
    esac
    started=$(date +%s)
    delay=1
    while :; do
        reason=""
        if reply=$("$bus" call --session --timeout 2 --dest org.kde.plasmashell \
           --object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript "$script" 2>&1); then
            case "$reply" in
                "('RAWYA_APPLIED',)")
                    if mkdir -p "$state" && (umask 077; : > "$marker"); then
                        printf '%s\n' "Abo Rawya $component: applied after $(($(date +%s) - started))s." >&2
                        return 0
                    fi
                    printf '%s\n' "Abo Rawya $component: applied, but could not save its completion marker." >&2
                    return 1 ;;
                "('RAWYA_WAIT',)")
                    # Plasma is running and answered: it simply has not created
                    # this yet. That is the case worth waiting a minute for.
                    reason="Plasma answered but had no $waiting_for" ;;
                *)
                    reason="the script threw: $reply"
                    printf '%s\n' "Abo Rawya $component: failed after $(($(date +%s) - started))s: $reason" >&2
                    return 1 ;;
            esac
        else
            case "$reply" in
                *ServiceUnknown*|*NameHasNoOwner*|*NoReply*|*UnknownObject*)
                    reason="plasmashell was not reachable yet ($reply)" ;;
                *)
                    printf '%s\n' "Abo Rawya $component: failed after $(($(date +%s) - started))s: gdbus refused: $reply" >&2
                    return 1 ;;
            esac
        fi
        elapsed=$(($(date +%s) - started))
        if [ "$elapsed" -ge "$RAWYA_PLASMA_WAIT_SECONDS" ]; then
            printf '%s\n' "Abo Rawya $component: gave up after ${elapsed}s: $reason. No success recorded." >&2
            return 1
        fi
        sleep "$delay"
        # A second apart at first, because a slow session usually catches up
        # quickly; then every two seconds, so a full minute is ~35 calls.
        if [ "$delay" -lt 10 ]; then delay=$((delay + 1)); else delay=2; fi
    done
}
