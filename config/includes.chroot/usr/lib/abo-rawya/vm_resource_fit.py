"""Does the guest's share of the machine still fit what it actually uses?

The owner's rule is that the guest gets a share of the machine, not the machine.
`vm_resources` proposes the first share; this module judges that share afterwards,
from what the guest actually used: it says whether the guest is squeezed, whether
it is holding more than it uses, and whether a change would leave the host with
room to work.

It reads numbers that a measurement already produced. It allocates nothing,
changes no domain and calls nothing.
"""
OK = "ok"
ATTENTION = "attention"
REFUSE = "refuse"
UNKNOWN = "unknown"
STATES = (OK, ATTENTION, REFUSE, UNKNOWN)
SQUEEZED_PERCENT = 90
SPARE_PERCENT = 40
MAX_STEAL_PERCENT = 5
HOST_RESERVE_MIB = 4096
MIN_GUEST_RAM_MIB = 4096
MIN_GUEST_VCPUS = 2


def _result(state, reasons, **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "reasons": list(reasons)}
    result.update(extra)
    return result


def _number(value, name, low, high):
    if type(value) is not int:
        raise ValueError("{} must be a whole number".format(name))
    if not low <= value <= high:
        raise ValueError("{} is outside {}..{}".format(name, low, high))
    return value


def judge_sample(sample):
    """Judge one recorded usage sample against the share the guest was given."""
    if not isinstance(sample, dict):
        raise ValueError("the sample must be a mapping")
    allocated = _number(sample.get("allocated_mib"), "the allocated memory", 512, 262144)
    peak = _number(sample.get("peak_used_mib"), "the peak memory used", 0, 262144)
    steal = _number(sample.get("steal_percent"), "the steal percentage", 0, 100)
    if peak > allocated:
        return _result(ATTENTION,
                       ["the guest used {} MiB of {} MiB, more than its share".format(
                           peak, allocated)],
                       used_percent=round(peak * 100 / allocated))
    percent = round(peak * 100 / allocated)
    reasons = []
    state = OK
    if percent >= SQUEEZED_PERCENT:
        state = ATTENTION
        reasons.append("the guest used {}% of its memory; give it more".format(percent))
    elif percent <= SPARE_PERCENT:
        reasons.append("the guest used {}% of its memory; it could give some back".format(percent))
    if steal > MAX_STEAL_PERCENT:
        state = ATTENTION
        reasons.append("the host held the guest back for {}% of the time".format(steal))
    if state == OK:
        reasons.append("the guest used {}% of its memory with {}% steal".format(percent, steal))
    return _result(state, reasons, used_percent=percent, steal_percent=steal)


def plan_change(host, current, proposed):
    """Say whether moving the guest to a new share leaves the host room to work."""
    if not isinstance(host, dict) or not isinstance(current, dict) or not isinstance(proposed, dict):
        raise ValueError("the host, current and proposed shares must be mappings")
    total = _number(host.get("total_mib"), "the host memory", 2048, 4194304)
    free = _number(host.get("free_mib"), "the host free memory", 0, total)
    host_cpus = _number(host.get("cpus"), "the host CPU count", 1, 1024)
    now_mib = _number(current.get("ram_mib"), "the current memory", 0, total)
    now_cpus = _number(current.get("vcpus"), "the current vCPU count", 0, host_cpus)
    want_mib = _number(proposed.get("ram_mib"), "the proposed memory", 0, 4194304)
    want_cpus = _number(proposed.get("vcpus"), "the proposed vCPU count", 0, 1024)
    if want_mib < MIN_GUEST_RAM_MIB:
        return _result(REFUSE, ["the guest needs at least {} MiB".format(MIN_GUEST_RAM_MIB)])
    if want_cpus < MIN_GUEST_VCPUS:
        return _result(REFUSE, ["the guest needs at least {} vCPUs".format(MIN_GUEST_VCPUS)])
    available = free + now_mib
    left = available - want_mib
    if left < HOST_RESERVE_MIB:
        return _result(REFUSE,
                       ["the change would leave the host {} MiB; it keeps {} MiB".format(
                           left, HOST_RESERVE_MIB)],
                       host_left_mib=left)
    if want_cpus > host_cpus - 1:
        return _result(REFUSE,
                       ["{} vCPUs would leave the host without a CPU of its own".format(want_cpus)],
                       host_left_mib=left)
    reasons = ["the change leaves the host {} MiB and {} CPU(s)".format(
        left, host_cpus - want_cpus)]
    state = OK
    if want_mib > now_mib:
        reasons.append("the guest grows by {} MiB".format(want_mib - now_mib))
    elif want_mib < now_mib:
        reasons.append("the guest gives back {} MiB".format(now_mib - want_mib))
    return _result(state, reasons, host_left_mib=left)


def describe(result):
    """Return one short English sentence describing a judged sample or change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned result")
    if result["state"] == OK:
        return "It fits: {}.".format(result["reasons"][0])
    if result["state"] == ATTENTION:
        return "Needs attention: {}.".format("; ".join(result["reasons"]))
    if result["state"] == REFUSE:
        return "Refused: {}.".format("; ".join(result["reasons"]))
    return "Unknown: {}.".format("; ".join(result["reasons"]))
