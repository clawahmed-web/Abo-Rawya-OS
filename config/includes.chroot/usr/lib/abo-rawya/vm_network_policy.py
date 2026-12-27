"""The guest network stays private: NAT only, with no inbound door opened.

The owner's rule for the Windows guest is that it reaches the internet the way
any other program on the machine does, and that nothing outside can reach it
unless he opens that himself. This module reads a network definition and a
domain definition as text and says, with a reason on every line, whether that
rule holds.

It reads text only: it never calls libvirt, never starts a network, never edits
an XML file and never opens a port.
"""
import xml.etree.ElementTree as ET

MAX_BYTES = 256 * 1024
STATES = ("ok", "attention", "unknown")
# A forward mode that keeps the guest behind the host's address translation.
PRIVATE_FORWARD_MODES = ("nat", "none")
# A domain interface type that still goes through the host's own stack.
PRIVATE_INTERFACE_TYPES = ("network", "user")


def _section(state, reasons, **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "reasons": list(reasons)}
    result.update(extra)
    return result


def _text(text, what):
    """Refuse a wrong type or an oversized definition; an empty one is answered as unknown."""
    if not isinstance(text, str):
        raise ValueError("the {} must be text".format(what))
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("the {} exceeds the size limit".format(what))
    return text


def _root(text, what):
    if not text.strip():
        return None
    try:
        return ET.fromstring(text)
    except ET.ParseError:
        return None


def check_network_xml(text):
    """Say whether one libvirt network definition keeps the guest private."""
    root = _root(_text(text, "network definition"), "network definition")
    if root is None:
        return _section("unknown", ["the network definition is not readable XML"])
    if root.tag != "network":
        return _section("unknown", ["the definition is not a libvirt network"])
    forward = root.find("forward")
    mode = (forward.get("mode") or "nat") if forward is not None else "nat"
    host_interfaces = []
    port_forwards = 0
    if forward is not None:
        host_interfaces = [item.get("dev") for item in forward.findall("interface")
                           if item.get("dev")]
        if forward.get("dev"):
            host_interfaces.append(forward.get("dev"))
        port_forwards = len(forward.findall("port"))
    reasons = []
    state = "ok"
    if mode not in PRIVATE_FORWARD_MODES:
        state = "attention"
        reasons.append("the network forwards in {} mode, not NAT".format(mode))
    if host_interfaces:
        state = "attention"
        reasons.append("the network is bound to a host interface: {}".format(
            ", ".join(host_interfaces)))
    if port_forwards:
        state = "attention"
        reasons.append("the network forwards {} port(s) to the guest".format(port_forwards))
    if state == "ok":
        reasons.append("the network is {} and opens no port to the guest".format(mode))
    ip = root.find("ip")
    address = ip.get("address") if ip is not None else None
    dhcp = ip.find("dhcp") if ip is not None else None
    reservations = len(dhcp.findall("host")) if dhcp is not None else 0
    return _section(state, reasons, mode=mode, host_interfaces=host_interfaces,
                    port_forwards=port_forwards, address=address,
                    dhcp_reservations=reservations)


def check_domain_xml(text):
    """Say whether one domain definition attaches the guest privately."""
    root = _root(_text(text, "domain definition"), "domain definition")
    if root is None:
        return _section("unknown", ["the domain definition is not readable XML"])
    if root.tag != "domain":
        return _section("unknown", ["the definition is not a libvirt domain"])
    interfaces = []
    reasons = []
    state = "ok"
    for device in root.findall("./devices/interface"):
        kind = device.get("type") or "unknown"
        source = device.find("source")
        target = None
        if source is not None:
            target = source.get("network") or source.get("bridge") or source.get("dev")
        interfaces.append({"type": kind, "source": target})
        if kind not in PRIVATE_INTERFACE_TYPES:
            state = "attention"
            reasons.append("an interface of type {} attaches the guest directly".format(kind))
    hostdevs = root.findall("./devices/hostdev")
    if hostdevs:
        state = "attention"
        reasons.append("{} host device(s) are passed through to the guest".format(len(hostdevs)))
    if not interfaces:
        state = "attention"
        reasons.append("the domain has no network interface")
    if state == "ok":
        reasons.append("{} interface(s), all through the host's own network".format(
            len(interfaces)))
    return _section(state, reasons, interfaces=interfaces, hostdevs=len(hostdevs))


def check_vm(network_xml=None, domain_xml=None):
    """Check both definitions and give one verdict for the guest."""
    parts = {}
    parts["network"] = (check_network_xml(network_xml) if network_xml is not None
                        else _section("unknown", ["no network definition was given"]))
    parts["domain"] = (check_domain_xml(domain_xml) if domain_xml is not None
                       else _section("unknown", ["no domain definition was given"]))
    states = [part["state"] for part in parts.values()]
    if "attention" in states:
        overall = "attention"
    elif "unknown" in states:
        overall = "unknown"
    else:
        overall = "ok"
    attention = [name for name, part in parts.items() if part["state"] == "attention"]
    return {"state": overall, "parts": parts, "attention": attention}


def describe_policy(result):
    """Return one short English sentence describing a checked guest."""
    if not isinstance(result, dict) or set(result.get("parts") or {}) != {"network", "domain"}:
        raise ValueError("result must be a checked guest")
    state = result.get("state")
    if state == "ok":
        return "The guest network is private: NAT only, no port forwarded, no device passed through."
    if state == "attention":
        return "The guest network opens access: {}.".format(", ".join(result.get("attention") or []))
    if state == "unknown":
        unknown = [name for name, part in result["parts"].items() if part["state"] == "unknown"]
        return "The guest network state is unknown: {}.".format(", ".join(unknown))
    raise ValueError("state is not recognised")
