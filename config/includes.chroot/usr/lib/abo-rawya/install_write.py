"""The write itself: the commands, in order, and the one place that runs them.

`disk_write_guard` answers whether a write may happen; `install_review` gathers the
facts that make that answer worth trusting; `install_window` shows it. None of them
writes anything. This module is the piece that turns an approved answer into the
exact commands and runs them - once, in order, stopping at the first failure.

Four rules hold:

* Nothing runs unless the guard allowed this exact device and this exact action.
  The module asks `disk_write_guard` itself, so a caller cannot pass "approved" in
  as a value and hope.
* The commands are data. `plan()` returns argv lists, so the owner can read what
  will run and a test can read it without a disk.
* The runner is handed in. This module imports no process library and starts
  nothing by itself; the installer is the only caller that passes a real runner.
* A step that fails stops the run. Half a partition table is not a state anyone
  should discover later.

The sizes are the installer's, not a default: 512 MiB ESP and the rest for the
root, which is what the image needs and nothing more.
"""
import disk_write_guard

ESP_BYTES = 512 * 1024 * 1024
ESP_TYPE = "ef00"        # EFI system partition
ROOT_TYPE = "8300"       # Linux filesystem

# Why each command is there, in both languages: the window shows them beside the
# commands, and an English window with Arabic notes is a half-translated screen.
WHY = {
    "zap": {"en": "erase the old partition table", "ar": "امسح جدول التقسيم القديم"},
    "esp": {"en": "the first partition for booting", "ar": "قسط أول للإقلاع"},
    "root": {"en": "the rest for the system", "ar": "الباقي للنظام"},
    "probe": {"en": "make the kernel read the new table", "ar": "خلّي النواة تشوف الجدول الجديد"},
    "mkfs_esp": {"en": "make the boot filesystem", "ar": "هيّئ قسم الإقلاع"},
    "mkfs_root": {"en": "make the system filesystem", "ar": "هيّئ قسم النظام"},
    "format": {"en": "make one filesystem on the whole disk", "ar": "هيّئ القرص كله"},
    "wipe": {"en": "remove the signatures from the disk", "ar": "امسح التوقيعات من القرص"},
}


def why(key, language="en"):
    """The reason for one command, in the interface language."""
    entry = WHY.get(key) or {}
    return entry.get(language) or entry.get("en") or key


PARTITION = disk_write_guard.PARTITION
FORMAT = disk_write_guard.FORMAT
WIPE = disk_write_guard.WIPE

# Actions this module knows how to carry out. The guard knows two more that are
# not writes of this shape; saying so is better than pretending.
SUPPORTED = (PARTITION, FORMAT, WIPE)


def _partition_name(device, index):
    """`/dev/nvme0n1` + 1 is `/dev/nvme0n1p1`; `/dev/sda` + 1 is `/dev/sda1`."""
    last = device[-1:]
    separator = "p" if last.isdigit() else ""
    return "%s%s%d" % (device, separator, index)


def _steps(action, device):
    """The commands for one action, as argv lists, in the order they must run."""
    if action == PARTITION:
        esp = _partition_name(device, 1)
        root = _partition_name(device, 2)
        return [
            (["sgdisk", "--zap-all", device], "zap"),
            (["sgdisk", "--new=1:0:+%dM" % (ESP_BYTES // (1024 * 1024)),
              "--typecode=1:%s" % ESP_TYPE, device], "esp"),
            (["sgdisk", "--new=2:0:0", "--typecode=2:%s" % ROOT_TYPE, device], "root"),
            (["partprobe", device], "probe"),
            (["mkfs.fat", "-F32", "-n", "RAWYA-ESP", esp], "mkfs_esp"),
            (["mkfs.ext4", "-F", "-L", "rawya-root", root], "mkfs_root"),
        ]
    if action == FORMAT:
        return [(["mkfs.ext4", "-F", "-L", "rawya-root", device], "format")]
    if action == WIPE:
        return [(["wipefs", "-a", device], "wipe")]
    raise ValueError("the write module does not carry out %r" % (action,))


def plan(request):
    """What would run for this request, and whether it may run at all."""
    answer = disk_write_guard.check(request)
    if not answer["allowed"]:
        return {"allowed": False, "reason": answer["reason"], "line": answer["line"],
                "action": answer["action"], "device": answer["device"], "steps": []}
    if answer["action"] not in SUPPORTED:
        raise ValueError("the write module does not carry out %r" % (answer["action"],))
    steps = [{"argv": argv, "why": why(key), "why_key": key}
             for argv, key in _steps(answer["action"], answer["device"])]
    return {"allowed": True, "reason": "", "line": answer["line"],
            "action": answer["action"], "device": answer["device"], "steps": steps}


def describe(planned, language="en"):
    """One line per command, for the owner to read before anything runs."""
    if not planned.get("allowed"):
        return [planned.get("line") or "الكتابة مش مسموحة."]
    return ["%s  # %s" % (" ".join(step["argv"]), why(step.get("why_key"), language))
            for step in planned["steps"]]


def execute(planned, runner):
    """Run the steps in order with the runner given, and stop at the first failure.

    `runner(argv)` returns an object with a `returncode` (and usually `stdout` and
    `stderr`), the way `subprocess.run` does. Nothing here imports a process
    library: a caller that has no business writing to a disk cannot get one by
    accident.
    """
    if not isinstance(planned, dict) or not planned.get("allowed"):
        raise ValueError("refusing to run a write the guard did not allow")
    steps = planned.get("steps") or []
    if not steps:
        raise ValueError("refusing to run a write with no steps")
    ran = []
    for step in steps:
        argv = step["argv"]
        result = runner(argv)
        code = getattr(result, "returncode", None)
        ran.append({"argv": argv, "returncode": code})
        if code != 0:
            output = getattr(result, "stderr", "") or getattr(result, "stdout", "")
            return {"ok": False, "ran": ran, "failed": {"argv": argv, "returncode": code,
                                                        "output": output}}
    return {"ok": True, "ran": ran, "failed": None}
