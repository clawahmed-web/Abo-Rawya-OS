"""Conservative EXE routing advice; never starts a process or certifies isolation."""
from dataclasses import dataclass
from pathlib import Path
import shutil
from pe_inspect import inspect_pe


@dataclass(frozen=True)
class Recommendation:
    engine: str
    reason: str
    requires_consent: bool = True


def recommend(path, *, trusted=False, game=False, which=shutil.which):
    """Return an engine recommendation, not an executable command.

    Trust and game classification require an explicit caller decision.
    Tool presence alone does not establish VM readiness or game compatibility.
    """
    if Path(path).suffix.lower() != ".exe":
        return Recommendation("blocked", "Only EXE applications are handled here.")
    try:
        info = inspect_pe(path)
    except (OSError, ValueError) as exc:
        return Recommendation("blocked", "Invalid or unreadable PE: " + str(exc))
    if info.kind != "application" or info.subsystem not in (2, 3):
        return Recommendation("blocked", "Not a supported user-mode GUI or console application.")
    if info.architecture not in ("x86", "x86_64"):
        return Recommendation("blocked", "No verified runtime for this architecture on the x86-64 host.")
    vm = bool(which("virsh"))
    if trusted is not True:
        if vm:
            return Recommendation("windows-vm-review", "Unknown trust: review a disposable isolated guest; no automatic host launch.")
        return Recommendation("blocked", "Unknown trust and no VM client detected.")
    if game is True and (which("umu-run") or which("steam")):
        return Recommendation("proton-review", "Review installed Proton and umu-launcher; Steam presence alone is not sufficient.")
    if which("wine"):
        return Recommendation("wine-review", "Review Wine compatibility; a separate prefix is not a security sandbox.")
    if vm:
        return Recommendation("windows-vm-review", "Wine missing; review a licensed local guest and its isolation.")
    return Recommendation("blocked", "No candidate runtime detected.")
