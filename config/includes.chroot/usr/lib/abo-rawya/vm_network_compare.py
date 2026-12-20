"""Correlate libvirt DHCP leases with QEMU guest-agent observations."""
import re

_UUID = re.compile(r"^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$")
_MAC = re.compile(r"^(?:[0-9a-f]{2}:){5}[0-9a-f]{2}$")


def compare_guest_network_reports(lease_report, agent_report):
    """Compare two read-only snapshots; never infer DNS or internet reachability."""
    if not isinstance(lease_report, dict) or not isinstance(agent_report, dict):
        raise ValueError("Both DHCP lease and guest-agent reports are required")
    lease_uuid = lease_report.get("uuid", "")
    agent_uuid = agent_report.get("uuid", "")
    if not isinstance(lease_uuid, str) or not _UUID.fullmatch(lease_uuid):
        raise ValueError("DHCP report has an invalid guest UUID")
    if not isinstance(agent_uuid, str) or not _UUID.fullmatch(agent_uuid):
        raise ValueError("Guest-agent report has an invalid guest UUID")
    if lease_uuid.lower() != agent_uuid.lower():
        raise ValueError("Network reports belong to different guests")
    leases = lease_report.get("leases")
    interfaces = agent_report.get("interfaces")
    if not isinstance(leases, list) or not isinstance(interfaces, list):
        raise ValueError("Network report contents are invalid")

    by_mac = {}
    for lease in leases:
        if not isinstance(lease, dict):
            continue
        mac = lease.get("mac", "")
        ip = lease.get("ip", "")
        if isinstance(mac, str) and _MAC.fullmatch(mac.lower()) and isinstance(ip, str):
            by_mac.setdefault(mac.lower(), set()).add(ip)
    seen = set()
    comparisons = []
    for nic in interfaces:
        if not isinstance(nic, dict):
            continue
        name = nic.get("name", "unknown")
        mac = nic.get("mac", "")
        addresses = nic.get("addresses", [])
        guest_ips = {
            item.get("ip") for item in addresses
            if isinstance(item, dict) and isinstance(item.get("ip"), str)
        } if isinstance(addresses, list) else set()
        if not isinstance(mac, str) or not _MAC.fullmatch(mac.lower()):
            status = "mac-unavailable"
            lease_ips = set()
        else:
            mac = mac.lower()
            seen.add(mac)
            lease_ips = by_mac.get(mac, set())
            if not lease_ips:
                status = "no-dhcp-lease-for-mac"
            elif guest_ips & lease_ips:
                status = "matched"
            else:
                status = "address-mismatch"
        comparisons.append({
            "interface": str(name)[:64],
            "mac": mac.lower() if isinstance(mac, str) and _MAC.fullmatch(mac.lower()) else "",
            "status": status,
            "guest_ips": sorted(guest_ips)[:64],
            "lease_ips": sorted(lease_ips)[:64],
        })
    unmatched_leases = sorted(mac for mac in by_mac if mac not in seen)
    counts = {key: sum(row["status"] == key for row in comparisons) for key in (
        "matched", "address-mismatch", "no-dhcp-lease-for-mac", "mac-unavailable"
    )}
    return {
        "uuid": lease_uuid.lower(),
        "comparisons": comparisons,
        "unmatched_lease_macs": unmatched_leases,
        "counts": counts,
        "evidence": "snapshot-correlation-only",
    }
