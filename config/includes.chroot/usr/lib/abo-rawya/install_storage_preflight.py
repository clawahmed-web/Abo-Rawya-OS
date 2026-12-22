"""Read-only, bounded block-device inventory for installer preflight.

This module never partitions, formats, mounts, unmounts, or writes to a device.
"""
import json
import subprocess


_LSBLK_COMMAND = (
    "lsblk", "--json", "--bytes",
    "--output", "NAME,PATH,TYPE,SIZE,MODEL,TRAN,RM,RO,MOUNTPOINTS",
)
_MAX_INPUT_BYTES = 1024 * 1024
_MAX_NODES = 512
_MAX_DEPTH = 8
_PROTECTED_MOUNTS = {"/", "/boot", "/boot/efi", "/efi"}


def _positive_limit(value, label):
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError("{} must be a positive integer".format(label))


def parse_lsblk_inventory(payload, max_bytes=_MAX_INPUT_BYTES):
    """Parse bounded lsblk JSON into disk summaries without serial numbers."""
    _positive_limit(max_bytes, "max_bytes")
    if not isinstance(payload, (str, bytes)):
        raise ValueError("lsblk output must be UTF-8 JSON text")
    try:
        raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        if not raw or len(raw) > max_bytes:
            raise ValueError("lsblk output is empty or exceeds the byte limit")
        decoded = raw.decode("utf-8")

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("duplicate JSON object key")
                result[key] = value
            return result

        document = json.loads(decoded, object_pairs_hook=unique_object)
    except (UnicodeEncodeError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("lsblk output is not valid bounded UTF-8 JSON") from exc

    if not isinstance(document, dict) or not isinstance(document.get("blockdevices"), list):
        raise ValueError("lsblk output has no blockdevices list")

    count = 0
    disks = []

    def walk(node, depth, inherited_mounts=()):
        nonlocal count
        count += 1
        if count > _MAX_NODES or depth > _MAX_DEPTH:
            raise ValueError("lsblk device tree exceeds safety limits")
        if not isinstance(node, dict):
            raise ValueError("lsblk device entry must be an object")

        path = node.get("path")
        kind = node.get("type")
        size = node.get("size")
        if not isinstance(path, str) or not path.startswith("/dev/") or len(path) > 256:
            raise ValueError("lsblk device path is invalid")
        if not isinstance(kind, str) or len(kind) > 32:
            raise ValueError("lsblk device type is invalid")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            raise ValueError("lsblk device size is invalid")

        mounts = node.get("mountpoints")
        if mounts is None:
            mounts = []
        if not isinstance(mounts, list) or len(mounts) > 16:
            raise ValueError("lsblk mountpoints are invalid")
        own_mounts = []
        for mount in mounts:
            if mount is None:
                continue
            if not isinstance(mount, str) or len(mount) > 256:
                raise ValueError("lsblk mountpoint is invalid")
            own_mounts.append(mount)
        all_mounts = tuple(inherited_mounts) + tuple(own_mounts)

        children = node.get("children") or []
        if not isinstance(children, list):
            raise ValueError("lsblk children must be a list")
        child_summaries = [walk(child, depth + 1, all_mounts) for child in children]

        if kind != "disk":
            return {"mountpoints": all_mounts}

        model = node.get("model") or ""
        transport = node.get("tran") or ""
        removable = node.get("rm", False)
        read_only = node.get("ro", False)
        if not isinstance(model, str) or len(model) > 128:
            raise ValueError("lsblk model is invalid")
        if not isinstance(transport, str) or len(transport) > 32:
            raise ValueError("lsblk transport is invalid")
        if not isinstance(removable, bool) or not isinstance(read_only, bool):
            raise ValueError("lsblk removable/read-only flags are invalid")

        descendant_mounts = set(all_mounts)
        for child in child_summaries:
            descendant_mounts.update(child["mountpoints"])
        protected_mounts = sorted(m for m in descendant_mounts if m in _PROTECTED_MOUNTS)
        any_mounted = bool(descendant_mounts)
        reasons = []
        if any_mounted:
            reasons.append("contains mounted filesystem")
        if read_only:
            reasons.append("device is read-only")
        disks.append({
            "path": path,
            "size_bytes": size,
            "model": model.strip(),
            "transport": transport.strip(),
            "removable": removable,
            "read_only": read_only,
            "mountpoints": sorted(descendant_mounts)[:16],
            "protected_mounts": protected_mounts,
            "protected": any_mounted or read_only,
            "manual_selection_allowed": size > 0 and not any_mounted and not read_only,
            "protection_reasons": reasons,
        })
        return {"mountpoints": descendant_mounts}

    for device in document["blockdevices"]:
        walk(device, 0)
    return disks


def collect_storage_inventory(runner=subprocess.run):
    """Run one fixed, read-only lsblk command; never invoke a shell or write."""
    try:
        result = runner(
            list(_LSBLK_COMMAND),
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError("Could not read local block-device inventory") from exc
    output = getattr(result, "stdout", None)
    if not isinstance(output, str):
        raise RuntimeError("Block-device inventory returned no text output")
    return parse_lsblk_inventory(output)
