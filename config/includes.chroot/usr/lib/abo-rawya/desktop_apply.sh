# Shared by Abo Rawya desktop defaults. This runs in the user's session.
apply_plasma_default() {
    component=$1
    script=$2
    state="${XDG_STATE_HOME:-$HOME/.local/state}/abo-rawya"
    enrolled="$HOME/.local/state/abo-rawya/desktop-defaults.pending"
    marker="$state/$component.done"
    [ -f "$enrolled" ] || return 0  # Do not change an existing profile.
    [ ! -f "$marker" ] || return 0
    if ! bus=$(command -v gdbus); then
        printf '%s\n' "Abo Rawya $component: gdbus is not available; default not confirmed." >&2
        return 1
    fi
    attempt=0
    while [ "$attempt" -lt 8 ]; do
        attempt=$((attempt + 1))
        if reply=$("$bus" call --session --timeout 2 --dest org.kde.plasmashell \
           --object-path /PlasmaShell --method org.kde.PlasmaShell.evaluateScript "$script" 2>&1); then
            case "$reply" in
                "('RAWYA_APPLIED',)")
                    if mkdir -p "$state" && (umask 077; : > "$marker"); then
                        return 0
                    fi
                    printf '%s\n' "Abo Rawya $component: applied, but could not save its completion marker." >&2
                    return 1 ;;
                "('RAWYA_WAIT',)") ;; # Plasma responds but has not created its desktop/panel.
                *) break ;;
            esac
        else
            case "$reply" in
                *ServiceUnknown*|*NameHasNoOwner*|*NoReply*|*UnknownObject*) ;;
                *) break ;;
            esac
        fi
        [ "$attempt" -eq 8 ] || sleep 1
    done
    printf '%s\n' "Abo Rawya $component: Plasma did not confirm the default ($reply). No success recorded." >&2
    return 1
}
