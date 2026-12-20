"""Read-only inspection of NICs attached to one local libvirt guest."""
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

_UUID = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")

def inspect_guest_interfaces(uuid, uri="qemu:///system", finder=shutil.which, runner=subprocess.run):
    if uri not in ("qemu:///system", "qemu:///session"):
        raise ValueError("Only local libvirt connections are allowed")
    if not isinstance(uuid, str) or not _UUID.fullmatch(uuid):
        raise ValueError("A valid guest UUID is required")
    virsh = finder("virsh")
    if not virsh:
        raise FileNotFoundError("virsh is not installed")
    result = runner([virsh, "--connect", uri, "dumpxml", uuid], capture_output=True, text=True, timeout=10, check=False)
    if result.returncode:
        raise ValueError("Unable to inspect selected guest: "+(result.stderr or result.stdout or "libvirt error").strip()[:300])
    try:
        root = ET.fromstring(result.stdout)
    except ET.ParseError as exc:
        raise ValueError("Selected guest returned invalid XML") from exc
    if root.findtext("uuid", "").lower() != uuid.lower():
        raise ValueError("Libvirt returned a different guest UUID")
    devices = root.find("devices")
    interfaces = []
    if devices is not None:
        for interface in devices.findall("interface"):
            source = interface.find("source")
            model = interface.find("model")
            mac = interface.find("mac")
            link = interface.find("link")
            interfaces.append({
                "type": interface.get("type", "unknown"),
                "source": dict(source.attrib) if source is not None else {},
                "model": model.get("type", "unspecified") if model is not None else "unspecified",
                "mac": mac.get("address", "") if mac is not None else "",
                "link_state": link.get("state", "default") if link is not None else "default",
            })
    return {"uuid": uuid.lower(), "interfaces": interfaces, "interface_count": len(interfaces)}
