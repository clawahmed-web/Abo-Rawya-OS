"""Which programs are using the machine: read from /proc, one process at a time.

Nothing here is guessed. A process whose files cannot be read is left out, a
value that is not a number is left out, and a share is only reported when two
readings a known time apart both exist. The list is bounded by the caller.
"""
from pathlib import Path

CLOCK_TICKS = 100  # Linux USER_HZ on every Debian kernel we ship
PAGE_BYTES = 4096


def parse_stat(text):
    """The fields of /proc/<pid>/stat that matter, with the name kept whole.

    The second field is the program name in brackets and may itself contain
    spaces and brackets, so it is taken from the first "(" to the last ")".
    """
    if not isinstance(text, str):
        raise ValueError("A stat line is text")
    start = text.find("(")
    end = text.rfind(")")
    if start <= 0 or end <= start:
        raise ValueError("A stat line has a name in brackets")
    try:
        pid = int(text[:start].strip())
    except ValueError as exc:
        raise ValueError("A stat line starts with the pid") from exc
    name = text[start + 1:end]
    rest = text[end + 1:].split()
    if len(rest) < 22:
        raise ValueError("A stat line is too short")
    try:
        utime, stime = int(rest[11]), int(rest[12])
        rss_pages = int(rest[21])
    except ValueError as exc:
        raise ValueError("A stat line has numbers where numbers belong") from exc
    return {"pid": pid, "name": name, "state": rest[0],
            "cpu_ticks": utime + stime, "rss_bytes": max(0, rss_pages) * PAGE_BYTES}


def parse_status(text):
    """The resident memory of one process, in bytes, or None when it is absent."""
    for line in text.splitlines():
        key, sep, value = line.partition(":")
        if sep and key == "VmRSS":
            parts = value.split()
            if len(parts) == 2 and parts[1] == "kB":
                try:
                    return int(parts[0]) * 1024
                except ValueError:
                    return None
    return None


def cpu_share(before, after, seconds, cores=1):
    """Each process's share of one core, from two readings a known time apart."""
    if not isinstance(before, dict) or not isinstance(after, dict):
        return {}
    if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or seconds <= 0:
        return {}
    if type(cores) is not int or cores <= 0:
        return {}
    shares = {}
    for pid, ticks in after.items():
        if pid not in before:
            continue
        grown = ticks - before[pid]
        if grown < 0:
            continue
        shares[pid] = round(100 * (grown / CLOCK_TICKS) / seconds, 1)
    return shares


def snapshot(proc=Path("/proc")):
    """Every process this user can read, as rows: pid, name, memory, ticks."""
    rows = []
    try:
        entries = sorted(Path(proc).iterdir())
    except OSError:
        return rows
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            stat = parse_stat((entry / "stat").read_text(encoding="utf-8", errors="replace"))
        except (OSError, ValueError):
            continue
        rows.append(stat)
    return rows


def top(rows, key, count=5):
    """The biggest rows by one key, largest first, with ties broken by pid."""
    if not isinstance(rows, list):
        raise ValueError("Rows are a list")
    if key not in ("rss_bytes", "cpu_percent"):
        raise ValueError("Unknown key")
    if type(count) is not int or count <= 0:
        raise ValueError("A count is a positive whole number")
    usable = [row for row in rows if isinstance(row.get(key), (int, float))]
    return sorted(usable, key=lambda row: (-row[key], row["pid"]))[:count]


def describe(rows, language=None):
    """One Arabic line per program: name, memory and share, never a bare number."""
    from localization import digits
    lines = []
    for row in rows:
        memory = row.get("rss_bytes")
        share = row.get("cpu_percent")
        parts = [row.get("name", "?")]
        if isinstance(memory, (int, float)):
            parts.append(digits(round(memory / 1048576, 1), language) + " م.ب")
        if isinstance(share, (int, float)):
            parts.append(digits(share, language) + "٪")
        lines.append(" · ".join(parts))
    return lines
