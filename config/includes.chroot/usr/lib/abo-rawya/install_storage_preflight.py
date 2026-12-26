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
            # Mounts live at any depth below a partition (LUKS, LVM, RAID), so a
            # child's mounts have to travel up with its own.
            merged = set(all_mounts)
            for child in child_summaries:
                merged.update(child["mountpoints"])
            return {"mountpoints": merged}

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


def estimate_install_capacity(disks, required_bytes, reserve_bytes=0):
    """Compare raw device capacity with a requested threshold; never infer free space.

    Protected, mounted, read-only, malformed, or zero-capacity devices are never
    reported as having install capacity. This is arithmetic on an lsblk snapshot,
    not filesystem free-space measurement or install-target approval.
    """
    _positive_limit(required_bytes, "required_bytes")
    if not isinstance(reserve_bytes, int) or isinstance(reserve_bytes, bool) or reserve_bytes < 0:
        raise ValueError("reserve_bytes must be a non-negative integer")
    if required_bytes > (2**63 - 1) - reserve_bytes:
        raise ValueError("required and reserve byte counts exceed the supported limit")
    if not isinstance(disks, list) or len(disks) > _MAX_NODES:
        raise ValueError("disks must be a bounded list")
    threshold = required_bytes + reserve_bytes
    results = []
    for disk in disks:
        if not isinstance(disk, dict):
            raise ValueError("disk entry must be an object")
        path = disk.get("path")
        size = disk.get("size_bytes")
        if not isinstance(path, str) or not path.startswith("/dev/") or len(path) > 256:
            raise ValueError("disk path is invalid")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0 or size > 2**63 - 1:
            raise ValueError("disk capacity is invalid")
        protected = disk.get("protected")
        eligible = disk.get("manual_selection_allowed")
        if not isinstance(protected, bool) or not isinstance(eligible, bool):
            raise ValueError("disk protection flags are invalid")
        if protected or not eligible or size == 0:
            status = "protected-or-ineligible"
        elif size < threshold:
            status = "insufficient-raw-capacity"
        else:
            status = "raw-capacity-meets-threshold"
        results.append({
            "path": path,
            "device_capacity_bytes": size,
            "required_bytes": required_bytes,
            "reserve_bytes": reserve_bytes,
            "threshold_bytes": threshold,
            "status": status,
        })
    return results


_IDENTITY_FIELDS = ("path", "size_bytes", "model", "transport", "removable")


def compare_storage_snapshots(previous, current):
    """Compare two bounded lsblk snapshots without claiming stable hardware identity.

    Only attributes already collected by the read-only inventory are compared.
    Serial numbers and other unique hardware identifiers are deliberately absent.
    Returned details contain paths and field names, never raw identity values.
    """
    for label, snapshot in (("previous", previous), ("current", current)):
        if not isinstance(snapshot, list) or len(snapshot) > _MAX_NODES:
            raise ValueError("{} snapshot must be a bounded list".format(label))
    def index_snapshot(snapshot):
        indexed = {}
        for item in snapshot:
            if not isinstance(item, dict):
                raise ValueError("snapshot entry must be an object")
            path = item.get("path")
            if not isinstance(path, str) or not path.startswith("/dev/") or len(path) > 256:
                raise ValueError("snapshot device path is invalid")
            if path in indexed:
                raise ValueError("snapshot contains duplicate device paths")
            for field in ("size_bytes",):
                value = item.get(field)
                if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > 2**63 - 1:
                    raise ValueError("snapshot capacity is invalid")
            for field in ("model", "transport"):
                value = item.get(field)
                if not isinstance(value, str) or len(value) > (128 if field == "model" else 32):
                    raise ValueError("snapshot identity text is invalid")
            for field in ("removable", "read_only", "protected", "manual_selection_allowed"):
                if not isinstance(item.get(field), bool):
                    raise ValueError("snapshot state flags are invalid")
            mounts = item.get("mountpoints")
            if not isinstance(mounts, list) or len(mounts) > 16 or any(
                not isinstance(mount, str) or len(mount) > 256 for mount in mounts
            ):
                raise ValueError("snapshot mountpoints are invalid")
            indexed[path] = item
        return indexed

    old = index_snapshot(previous)
    new = index_snapshot(current)
    old_paths, new_paths = set(old), set(new)
    added = sorted(new_paths - old_paths)
    removed = sorted(old_paths - new_paths)
    identity_changed = []
    safety_state_changed = []
    unchanged = []
    for path in sorted(old_paths & new_paths):
        changed_fields = [
            field for field in _IDENTITY_FIELDS
            if old[path].get(field) != new[path].get(field)
        ]
        if changed_fields:
            identity_changed.append({"path": path, "changed_fields": changed_fields})
        else:
            state_fields = [
                field for field in ("read_only", "protected", "manual_selection_allowed", "mountpoints")
                if old[path].get(field) != new[path].get(field)
            ]
            if state_fields:
                safety_state_changed.append({"path": path, "changed_fields": state_fields})
            else:
                unchanged.append(path)
    return {
        "added": added,
        "removed": removed,
        "identity_changed": identity_changed,
        "safety_state_changed": safety_state_changed,
        "unchanged": unchanged,
        "identity_guarantee": False,
    }
