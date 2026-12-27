"""Read-only partition layout and a dual-boot plan preview that never executes.

The owner's safety rule is that the installer must never touch a disk by itself:
the disks and partitions are shown, a change plan is displayed, and nothing is
written until there is an explicit confirmation. This module supplies the first
two halves for the dual-boot case and refuses to invent the third.

It reads one fixed, read-only `lsblk` snapshot. It never partitions, formats,
mounts, unmounts, opens a LUKS container, activates an LVM group, or writes to a
device. Serial numbers and UUIDs are not collected.

Unallocated space here is arithmetic on the snapshot (device size minus the
sizes of its partitions). It is not filesystem free space, it cannot see space
inside a LUKS or LVM container, and it says "unknown" rather than guessing.
"""
import json
import subprocess

_LSBLK = ("lsblk", "--json", "--bytes",
          "--output", "NAME,PATH,TYPE,SIZE,FSTYPE,MOUNTPOINTS,RM,RO,MODEL")
_MAX_BYTES = 1024 * 1024
_MAX_NODES = 512
_MAX_DEPTH = 8
_CONTAINERS = frozenset({"crypt", "lvm"})
_EFI_FILESYSTEMS = frozenset({"vfat", "fat32"})


def _walk(node, depth, budget):
    budget[0] += 1
    if budget[0] > _MAX_NODES or depth > _MAX_DEPTH:
        raise ValueError("partition tree exceeds safety limits")
    if not isinstance(node, dict):
        raise ValueError("device entry must be an object")
    path = node.get("path")
    kind = node.get("type")
    size = node.get("size")
    if not isinstance(path, str) or not path.startswith("/dev/") or len(path) > 256:
        raise ValueError("device path is invalid")
    if not isinstance(kind, str) or not kind or len(kind) > 32:
        raise ValueError("device type is invalid")
    if not isinstance(size, int) or isinstance(size, bool) or size < 0 or size > 2**63 - 1:
        raise ValueError("device size is invalid")
    fstype = node.get("fstype") or ""
    if not isinstance(fstype, str) or len(fstype) > 64:
        raise ValueError("filesystem type is invalid")
    mounts = node.get("mountpoints")
    if mounts is None:
        mounts = []
    if not isinstance(mounts, list) or len(mounts) > 16:
        raise ValueError("mountpoints are invalid")
    clean_mounts = []
    for mount in mounts:
        if mount is None:
            continue
        if not isinstance(mount, str) or len(mount) > 256:
            raise ValueError("mountpoint is invalid")
        clean_mounts.append(mount)
    children = node.get("children") or []
    if not isinstance(children, list):
        raise ValueError("children must be a list")
    removable = node.get("rm", False)
    read_only = node.get("ro", False)
    if not isinstance(removable, bool) or not isinstance(read_only, bool):
        raise ValueError("removable/read-only flags are invalid")
    child_nodes = [_walk(child, depth + 1, budget) for child in children]
    return {"path": path, "type": kind, "size_bytes": size, "fstype": fstype.strip(),
            "mountpoints": clean_mounts, "removable": removable,
            "read_only": read_only, "children": child_nodes}


def _flatten(node):
    out = [node]
    for child in node["children"]:
        out.extend(_flatten(child))
    return out


def parse_layout(payload, max_bytes=_MAX_BYTES):
    """Parse one bounded lsblk JSON snapshot into disks with their partitions."""
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if not isinstance(payload, (str, bytes)):
        raise ValueError("lsblk output must be UTF-8 JSON text")
    try:
        raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        if not raw or len(raw) > max_bytes:
            raise ValueError("lsblk output is empty or exceeds the byte limit")
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeEncodeError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise ValueError("lsblk output is not valid bounded UTF-8 JSON") from exc
    if not isinstance(document, dict) or not isinstance(document.get("blockdevices"), list):
        raise ValueError("lsblk output has no blockdevices list")
    budget = [0]
    roots = [_walk(node, 0, budget) for node in document["blockdevices"]]
    disks = []
    for root in roots:
        if root["type"] != "disk":
            continue
        flat = _flatten(root)
        partitions = [item for item in flat[1:] if item["type"] == "part"]
        containers = sorted({item["type"] for item in flat[1:] if item["type"] in _CONTAINERS})
        allocated = sum(item["size_bytes"] for item in partitions)
        esp = any(item["fstype"] in _EFI_FILESYSTEMS for item in flat[1:])
        if containers:
            unallocated = None
            free_state = "unknown"
            free_reason = "space inside {} is not visible in this snapshot".format(
                " and ".join(containers))
        elif allocated > root["size_bytes"]:
            unallocated = None
            free_state = "unknown"
            free_reason = "partition sizes exceed the device size in this snapshot"
        else:
            unallocated = root["size_bytes"] - allocated
            free_state = "measured"
            free_reason = ""
        disks.append({
            "path": root["path"],
            "size_bytes": root["size_bytes"],
            "removable": root["removable"],
            "read_only": root["read_only"],
            "partitions": [{"path": item["path"], "size_bytes": item["size_bytes"],
                            "fstype": item["fstype"], "mountpoints": item["mountpoints"]}
                           for item in partitions],
            "containers": containers,
            "allocated_bytes": allocated,
            "unallocated_bytes": unallocated,
            "free_space_state": free_state,
            "free_space_reason": free_reason,
            "efi_system_partition": esp,
            "mounted": any(item["mountpoints"] for item in flat),
        })
    return {"disks": disks}


def collect_layout(runner=subprocess.run):
    """Run the fixed read-only lsblk command once; never a shell, never a write."""
    try:
        result = runner(list(_LSBLK), check=True, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError("Could not read the local partition layout") from exc
    output = getattr(result, "stdout", None)
    if not isinstance(output, str):
        raise RuntimeError("Partition layout returned no text output")
    return parse_layout(output)


def plan_dual_boot(layout, target, required_bytes, uefi=True):
    """Preview what a dual-boot install would need. It never executes or reserves anything."""
    if not isinstance(layout, dict) or not isinstance(layout.get("disks"), list):
        raise ValueError("layout must be a collected partition layout")
    if not isinstance(target, str) or not target.startswith("/dev/") or len(target) > 256:
        raise ValueError("target must be an absolute device path")
    if not isinstance(required_bytes, int) or isinstance(required_bytes, bool) or required_bytes <= 0:
        raise ValueError("required_bytes must be a positive integer")
    if not isinstance(uefi, bool):
        raise ValueError("uefi must be a boolean")
    disk = next((item for item in layout["disks"] if item.get("path") == target), None)
    if disk is None:
        return {"state": "unknown", "executes": False, "target": target,
                "reasons": ["the target device is not in this snapshot"],
                "unallocated_bytes": None, "required_bytes": required_bytes}
    reasons = []
    state = "ok-to-plan"
    if disk.get("removable"):
        state = "blocked"
        reasons.append("the target is removable media")
    if disk.get("read_only"):
        state = "blocked"
        reasons.append("the target is read-only")
    if disk.get("mounted") and state != "blocked":
        state = "blocked"
        reasons.append("the target holds a mounted filesystem")
    unallocated = disk.get("unallocated_bytes")
    if disk.get("free_space_state") != "measured":
        state = "unknown"
        reasons.append(disk.get("free_space_reason") or "free space could not be measured")
    elif unallocated is not None and unallocated < required_bytes:
        state = "blocked"
        reasons.append("unallocated space is smaller than the required size")
    if uefi and not disk.get("efi_system_partition") and state != "blocked":
        state = "blocked"
        reasons.append("no EFI system partition is visible for a UEFI install")
    return {"state": state, "executes": False, "target": target,
            "unallocated_bytes": unallocated, "required_bytes": required_bytes,
            "partitions_visible": len(disk.get("partitions") or []),
            "reasons": reasons}


def describe_dual_boot_plan(plan):
    """Return one short English sentence describing a preview."""
    if not isinstance(plan, dict) or "executes" not in plan:
        raise ValueError("plan must be a preview result")
    if plan.get("executes"):
        raise ValueError("a preview must never report that it executed")
    state = plan.get("state")
    reasons = plan.get("reasons") or []
    if state == "ok-to-plan":
        return ("Preview only, nothing written: {} has room for the requested size; "
                "the owner still has to confirm.".format(plan.get("target")))
    if state == "blocked":
        return "Preview only: {} is blocked because {}.".format(
            plan.get("target"), "; ".join(reasons) or "of an unmet requirement")
    if state == "unknown":
        return "Preview only: {} cannot be planned yet because {}.".format(
            plan.get("target"), "; ".join(reasons) or "the facts are incomplete")
    raise ValueError("plan state is not recognised")
