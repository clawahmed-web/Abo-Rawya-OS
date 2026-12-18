"""Read-only Debian package status and APT simulation; no install or removal."""
import json
import re
import subprocess
import sys

from install_profiles import CORE, PROFILES, plan

_ALLOWED = CORE.union(*(profile.packages for profile in PROFILES.values()))
_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
_STATES = {"not-installed", "config-files", "half-installed", "unpacked",
           "half-configured", "triggers-awaited", "triggers-pending", "installed"}
_PACKAGE = re.compile(r"[a-z0-9][a-z0-9+.-]+")
_MAX_OUTPUT = 256 * 1024


class ReviewError(RuntimeError):
    pass


def _run(args, timeout, runner):
    try:
        result = runner(args, capture_output=True, text=True, timeout=timeout,
                        env=dict(_ENV), check=False)
    except (OSError, subprocess.TimeoutExpired, UnicodeError) as exc:
        raise ReviewError("Local package tool unavailable or timed out") from exc
    if len(result.stdout) + len(result.stderr) > _MAX_OUTPUT:
        raise ReviewError("Package tool output exceeds review limit")
    return result


def installed_packages(runner=subprocess.run):
    """Return only dpkg entries with fully installed status; never infer from a package name."""
    result = _run(["/usr/bin/dpkg-query", "-W",
                   "-f=${Package}\\t${db:Status-Status}\\n"], 15, runner)
    if result.returncode or not result.stdout.strip():
        raise ReviewError("Could not read trusted dpkg status")
    installed = set()
    for line in result.stdout.splitlines():
        fields = line.split("\t")
        if len(fields) != 2 or not _PACKAGE.fullmatch(fields[0]) or fields[1] not in _STATES:
            raise ReviewError("Unrecognized dpkg status record")
        if fields[1] == "installed":
            installed.add(fields[0])
    if not installed:
        raise ReviewError("No fully installed packages in dpkg status; inventory unknown")
    return frozenset(installed)


def simulate_packages(packages, runner=subprocess.run):
    """Use local APT metadata only, no sudo, shell, download, refresh or transaction."""
    if not isinstance(packages, (tuple, list)) or any(
            type(name) is not str or name not in _ALLOWED for name in packages):
        raise ValueError("Only allowlisted profile packages may be simulated")
    names = sorted(set(packages))
    if not names:
        return {"status": "no-missing", "changes": [], "detail": ""}
    result = _run(["/usr/bin/apt-get", "--simulate", "--no-remove", "install",
                   *names], 30, runner)
    lines = result.stdout.splitlines()
    if any(line.startswith(("Remv ", "Purg ")) for line in lines):
        return {"status": "blocked", "changes": [], "detail": "Removal proposed; rejected"}
    if result.returncode:
        detail = "\n".join((result.stderr or result.stdout).splitlines()[-8:])[:1500]
        return {"status": "blocked", "changes": [], "detail": detail or "APT simulation failed"}
    return {"status": "simulated", "changes": [
        line for line in lines if line.startswith(("Inst ", "Conf "))], "detail": ""}


def review_selection(selection, runner=subprocess.run):
    desired = plan(selection)
    installed = installed_packages(runner)
    result = plan(desired["profiles"], installed=installed)
    try:
        simulation = simulate_packages(result["missing"], runner)
    except ReviewError as exc:
        simulation = {"status": "blocked", "changes": [], "detail": str(exc)}
    return {"profiles": result["profiles"], "requested": result["requested"],
            "already_installed": result["already_installed"], "missing": result["missing"],
            "simulation": simulation}


def main(argv):
    try:
        result = review_selection(argv)
    except (ValueError, ReviewError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
