"""Read-only DHCP lease inspection for one local libvirt guest."""
import ipaddress
import re
import shutil
import subprocess

_UUID = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
_MAC = re.compile(r"^(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$")


def inspect_guest_dhcp_leases(uuid, uri="qemu:///system", finder=shutil.which, runner=subprocess.run):
    """Return parsed DHCP lease rows; never changes guest or host networking."""
    if uri not in ("qemu:///system", "qemu:///session"):
        raise ValueError("Only local libvirt connections are allowed")
    if not isinstance(uuid, str) or not _UUID.fullmatch(uuid):
        raise ValueError("A valid guest UUID is required")
    virsh = finder("virsh")
    if not virsh:
        raise FileNotFoundError("virsh is not installed")
    result = runner(
        [virsh, "--connect", uri, "domifaddr", uuid, "--source", "lease", "--full"],
        capture_output=True, text=True, timeout=10, check=False
    )
    if result.returncode:
        detail = (result.stderr or result.stdout or "libvirt error").strip()[:300]
        raise ValueError("Unable to inspect guest DHCP leases: " + detail)

    leases = []
    for line in (result.stdout or "").splitlines():
        fields = line.split()
        if len(fields) < 4 or not _MAC.fullmatch(fields[1]):
            continue
        try:
            address = ipaddress.ip_interface(fields[3])
        except ValueError:
            continue
        leases.append({
            "interface": fields[0][:64],
            "mac": fields[1].lower(),
            "protocol": fields[2][:16],
            "address": str(address),
            "ip": str(address.ip),
            "prefix": address.network.prefixlen,
        })
    return {"uuid": uuid.lower(), "leases": leases, "lease_count": len(leases), "source": "lease"}
