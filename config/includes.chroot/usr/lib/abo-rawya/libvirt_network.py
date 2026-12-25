"""Explicitly inspect and start only libvirt's predefined NAT network."""
import re, shutil, subprocess
import xml.etree.ElementTree as ET

def _local_uri(uri):
    if uri not in ("qemu:///system", "qemu:///session"):
        raise ValueError("Only local libvirt connections are allowed")

def _network_details(root):
    ip = root.find("ip")
    dhcp = ip.find("dhcp") if ip is not None else None
    ranges = []
    if dhcp is not None:
        for item in dhcp.findall("range"):
            start, end = item.get("start", ""), item.get("end", "")
            if start and end:
                ranges.append({"start": start, "end": end})
    dns = root.find("dns")
    forwarders = [item.get("addr") for item in dns.findall("forwarder") if item.get("addr")] if dns is not None else []
    return {"dhcp_ranges": ranges, "dns_forwarders": forwarders}

def inspect_default_network(uri="qemu:///system", finder=shutil.which, runner=subprocess.run):
    _local_uri(uri)
    virsh = finder("virsh")
    if not virsh:
        raise FileNotFoundError("virsh is not installed")
    info = runner([virsh, "--connect", uri, "net-info", "default"], capture_output=True, text=True, timeout=10, check=False)
    if info.returncode:
        raise ValueError("libvirt default network is unavailable; no network was changed")
    xml = runner([virsh, "--connect", uri, "net-dumpxml", "default"], capture_output=True, text=True, timeout=10, check=False)
    if xml.returncode:
        raise ValueError("Cannot inspect default network XML")
    try:
        root = ET.fromstring(xml.stdout)
    except ET.ParseError as exc:
        raise ValueError("Invalid default network XML") from exc
    forward = root.find("forward")
    if forward is None or forward.get("mode") != "nat":
        raise ValueError("Refusing to inspect/start default network: it is not explicitly configured as NAT")
    bridge = root.find("bridge")
    if bridge is None or not re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", bridge.get("name", "")):
        raise ValueError("Default NAT network has no valid managed bridge")
    active = any(line.strip().lower().startswith("active:") and line.split(":", 1)[1].strip().lower() == "yes" for line in info.stdout.splitlines())
    return {"active": active, "bridge": bridge.get("name"), "mode": "nat", **_network_details(root)}

def start_default_nat(uri="qemu:///system", finder=shutil.which, runner=subprocess.run):
    state = inspect_default_network(uri, finder, runner)
    if state["active"]:
        return "already-active"
    virsh = finder("virsh")
    result = runner([virsh, "--connect", uri, "net-start", "default"], capture_output=True, text=True, timeout=20, check=False)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "Unable to start default NAT network").strip()[:500])
    return "started"
