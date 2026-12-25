"""Read-only in-guest interface inspection through the QEMU guest agent."""
import ipaddress
import json
import re
import shutil
import subprocess

_UUID = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
_MAC = re.compile(r"^(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$")


def inspect_guest_agent_interfaces(uuid, uri="qemu:///system", finder=shutil.which, runner=subprocess.run):
    """Read addresses visible inside a selected guest; never changes guest state."""
    if uri not in ("qemu:///system", "qemu:///session"):
        raise ValueError("Only local libvirt connections are allowed")
    if not isinstance(uuid, str) or not _UUID.fullmatch(uuid):
        raise ValueError("A valid guest UUID is required")
    virsh = finder("virsh")
    if not virsh:
        raise FileNotFoundError("virsh is not installed")
    command = json.dumps({"execute": "guest-network-get-interfaces"}, separators=(",", ":"))
    result = runner(
        [virsh, "--connect", uri, "qemu-agent-command", uuid, command, "--timeout", "10"],
        capture_output=True, text=True, timeout=15, check=False
    )
    if result.returncode:
        detail = (result.stderr or result.stdout or "guest agent unavailable").strip()[:300]
        raise RuntimeError("Unable to query guest agent (install/start QEMU guest agent in the VM): " + detail)
    try:
        payload = json.loads(result.stdout or "")
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Guest agent returned invalid JSON") from exc
    rows = payload.get("return") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        error = payload.get("error") if isinstance(payload, dict) else None
        description = error.get("desc", "missing return list") if isinstance(error, dict) else "missing return list"
        raise ValueError("Guest agent interface response is invalid: " + str(description)[:200])

    interfaces = []
    for row in rows[:128]:
        if not isinstance(row, dict):
            continue
        name = row.get("name")
        mac = row.get("hardware-address", "")
        if not isinstance(name, str) or not name or len(name) > 64:
            continue
        if mac and (not isinstance(mac, str) or not _MAC.fullmatch(mac)):
            mac = ""
        addresses = []
        raw_addresses = row.get("ip-addresses", [])
        if isinstance(raw_addresses, list):
            for item in raw_addresses[:64]:
                if not isinstance(item, dict) or not isinstance(item.get("ip-address"), str):
                    continue
                try:
                    address = ipaddress.ip_address(item["ip-address"])
                    prefix = int(item.get("prefix", address.max_prefixlen))
                except (ValueError, TypeError):
                    continue
                if prefix < 0 or prefix > address.max_prefixlen:
                    continue
                family = item.get("ip-address-type", "ipv4" if address.version == 4 else "ipv6")
                if family not in ("ipv4", "ipv6") or (family == "ipv4") != (address.version == 4):
                    continue
                addresses.append({"ip": str(address), "prefix": prefix, "family": family})
        interfaces.append({
            "name": name,
            "mac": mac.lower(),
            "addresses": addresses,
            "address_count": len(addresses),
        })
    return {
        "uuid": uuid.lower(),
        "interfaces": interfaces,
        "interface_count": len(interfaces),
        "source": "qemu-guest-agent",
    }
