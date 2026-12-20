"""Read-only QEMU guest-agent health and capability inspection."""
import json
import re
import shutil
import subprocess

_UUID = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")


def inspect_guest_agent_capabilities(uuid, uri="qemu:///system", finder=shutil.which, runner=subprocess.run):
    if uri not in ("qemu:///system", "qemu:///session"):
        raise ValueError("Only local libvirt connections are allowed")
    if not isinstance(uuid, str) or not _UUID.fullmatch(uuid):
        raise ValueError("A valid guest UUID is required")
    virsh = finder("virsh")
    if not virsh:
        raise FileNotFoundError("virsh is not installed")
    command = json.dumps({"execute": "guest-info"}, separators=(",", ":"))
    result = runner(
        [virsh, "--connect", uri, "qemu-agent-command", uuid, command, "--timeout", "10"],
        capture_output=True, text=True, timeout=15, check=False
    )
    if result.returncode:
        detail = (result.stderr or result.stdout or "guest agent unavailable").strip()[:300]
        raise RuntimeError("QEMU guest agent did not respond: " + detail)
    try:
        payload = json.loads(result.stdout or "")
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Guest agent returned invalid JSON") from exc
    data = payload.get("return") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        error = payload.get("error") if isinstance(payload, dict) else None
        description = error.get("desc", "missing return object") if isinstance(error, dict) else "missing return object"
        raise ValueError("Guest agent capability response is invalid: " + str(description)[:200])
    commands = data.get("supported_commands", [])
    if not isinstance(commands, list):
        raise ValueError("Guest agent supported command list is invalid")
    supported = []
    for item in commands[:512]:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            name = item["name"]
            if re.fullmatch(r"[a-z][a-z0-9-]{0,63}", name):
                supported.append({"name": name, "enabled": item.get("enabled") is True})
    version = data.get("version", "")
    if not isinstance(version, str):
        version = ""
    return {
        "uuid": uuid.lower(),
        "version": version[:128],
        "supported_commands": supported,
        "command_count": len(supported),
        "network_interfaces_supported": any(x["name"] == "guest-network-get-interfaces" and x["enabled"] for x in supported),
        "source": "qemu-guest-agent-guest-info",
    }
