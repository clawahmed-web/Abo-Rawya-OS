"""One orderly way to stop a guest: ask it, wait, then ask the owner.

The owner's rule for the Windows guest is that it closes the way a real machine
closes: the guest is asked first, given time to save its work, and only forced
off when the owner says so after that time has passed. This module is the
decision itself, written as a pure function so it can be tested without a
machine: give it the guest's state, how long ago the request went out, and
whether the owner consented to a forced stop, and it says what to do next.

It never calls libvirt and never stops anything. The caller runs the action it
returns, and only the action it returns.
"""
GRACE_SECONDS = 180
FORCE_ACTION = "force-off"
WAIT_ACTION = "wait"
ASK_ACTION = "ask-owner"
REQUEST_ACTION = "request-acpi"
NOTHING_ACTION = "none"
REFUSE_ACTION = "refuse"
ACTIONS = (NOTHING_ACTION, REQUEST_ACTION, WAIT_ACTION, ASK_ACTION, FORCE_ACTION,
           REFUSE_ACTION)
OFF_STATES = ("shut off", "crashed")
RUNNING_STATES = ("running", "paused", "pmsuspended", "blocked")


def _plan(action, reason, **extra):
    if action not in ACTIONS:
        raise ValueError("unknown action")
    plan = {"action": action, "reason": reason}
    plan.update(extra)
    return plan


def plan_shutdown(state, requested_seconds=None, consent_to_force=False, grace_seconds=GRACE_SECONDS):
    """Return the next step for one guest, with the reason for it."""
    if not isinstance(state, str) or not state.strip():
        raise ValueError("the guest state must be text")
    if not isinstance(grace_seconds, int) or isinstance(grace_seconds, bool) or grace_seconds < 0:
        raise ValueError("the grace period must be a whole number of seconds")
    if requested_seconds is not None:
        if (not isinstance(requested_seconds, (int, float)) or isinstance(requested_seconds, bool)
                or requested_seconds < 0):
            raise ValueError("the elapsed time must be a number of seconds")
    state = state.strip().lower()
    if state in OFF_STATES:
        return _plan(NOTHING_ACTION, "the guest is already {}".format(state))
    if state not in RUNNING_STATES:
        return _plan(REFUSE_ACTION, "the guest state {} is not one this plan handles".format(state))
    if requested_seconds is None:
        return _plan(REQUEST_ACTION,
                     "ask the guest to shut down and start the {} second grace period".format(
                         grace_seconds))
    if requested_seconds < grace_seconds:
        return _plan(WAIT_ACTION,
                     "the guest was asked {} seconds ago; it has {} seconds left".format(
                         round(requested_seconds), round(grace_seconds - requested_seconds)),
                     remaining_seconds=round(grace_seconds - requested_seconds))
    if not consent_to_force:
        return _plan(ASK_ACTION,
                     "the guest did not stop within {} seconds; ask the owner before forcing it".format(
                         grace_seconds))
    return _plan(FORCE_ACTION,
                 "the guest did not stop within {} seconds and the owner agreed to force it".format(
                     grace_seconds))


def describe_plan(plan):
    """Return one short English sentence describing a plan."""
    if not isinstance(plan, dict) or plan.get("action") not in ACTIONS:
        raise ValueError("plan must be a returned plan")
    action = plan["action"]
    if action == NOTHING_ACTION:
        return "Nothing to do: the guest is already off."
    if action == REQUEST_ACTION:
        return "Ask the guest to shut down, then wait before anything else."
    if action == WAIT_ACTION:
        return "Wait: the guest still has {} seconds to close on its own.".format(
            plan.get("remaining_seconds", 0))
    if action == ASK_ACTION:
        return "Ask the owner: the guest did not close in time and forcing it is not agreed."
    if action == FORCE_ACTION:
        return "Force the guest off: the grace period passed and the owner agreed."
    return "Refuse: the guest state is not one this plan handles."
