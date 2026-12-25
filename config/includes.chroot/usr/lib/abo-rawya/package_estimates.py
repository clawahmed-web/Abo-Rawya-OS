"""Read-only, offline package size estimates from the local APT cache.

This module never refreshes indexes, downloads packages, or installs/removes software.
Reported values are estimates for package archives and installed package payloads;
APT dependency expansion, recommends, filesystem overhead and compression variance
are intentionally excluded and must be shown as such in the UI.
"""
import json
import re
import subprocess
import sys
from install_profiles import plan

_MAX_PACKAGES = 256
_MAX_OUTPUT = 256 * 1024
_PACKAGE = re.compile(r"^[a-z0-9][a-z0-9+.-]{0,127}$")


def parse_package_stanzas(output):
    """Return the first valid Size and Installed-Size values per package stanza."""
    records = {}
    for stanza in re.split(r"\n\s*\n", output.strip()):
        fields = {}
        for line in stanza.splitlines():
            if line.startswith((" ", "\t")) or ":" not in line:
                continue
            key, value = line.split(":", 1)
            if key in ("Package", "Size", "Installed-Size"):
                fields[key] = value.strip()
        name = fields.get("Package")
        if not name or not _PACKAGE.fullmatch(name):
            continue
        try:
            archive = int(fields["Size"])
            installed_kib = int(fields["Installed-Size"])
        except (KeyError, ValueError):
            continue
        if archive < 0 or installed_kib < 0 or archive > 2**40 or installed_kib > 2**30:
            continue
        records.setdefault(name, {"download_bytes": archive,
                                  "installed_bytes": installed_kib * 1024})
    return records


def estimate(selection, *, installed=(), show=None):
    """Estimate missing package archives using local apt-cache metadata only.

    show(package) must return apt-cache show output. Unknown packages remain unknown;
    they are never silently counted as zero.
    """
    requested = plan(selection, installed=installed)
    missing = requested["missing"]
    if len(missing) > _MAX_PACKAGES:
        raise ValueError("Package estimate exceeds the safe package limit")
    known = {}
    unknown = []
    for package in missing:
        if not _PACKAGE.fullmatch(package):
            unknown.append(package)
            continue
        try:
            output = show(package) if show else subprocess.run(
                ["apt-cache", "show", "--no-all-versions", package],
                check=False, capture_output=True, text=True, timeout=4,
                env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}
            ).stdout
            if not isinstance(output, str) or len(output) > _MAX_OUTPUT:
                raise ValueError("metadata output unavailable")
            parsed = parse_package_stanzas(output)
            if package not in parsed:
                unknown.append(package)
            else:
                known[package] = parsed[package]
        except (OSError, subprocess.SubprocessError, ValueError):
            unknown.append(package)
    download = sum(item["download_bytes"] for item in known.values())
    disk = sum(item["installed_bytes"] for item in known.values())
    return {
        "status": "complete" if not unknown else ("partial" if known else "unavailable"),
        "requested_count": len(requested["requested"]),
        "missing_count": len(missing),
        "estimated_count": len(known),
        "unknown_packages": unknown,
        "packages": known,
        "download_bytes": download,
        "additional_installed_bytes": disk,
        "basis": "local APT package metadata; missing packages only",
        "limitations": [
            "Offline estimate only; no package indexes were refreshed.",
            "Dependency closure, recommends, upgrades and already-installed package sizes are excluded.",
            "Archive compression, filesystem overhead and post-install growth may differ.",
            "Unknown package sizes are not treated as zero."
        ]
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        result = estimate(argv)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0 if result["status"] != "unavailable" else 2
    except (ValueError, OSError) as error:
        print(json.dumps({"status": "unavailable", "error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
