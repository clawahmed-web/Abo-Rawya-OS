"""Declarative optional installation profiles; never executes package commands.

Profiles are desired selections, not evidence of installed software. Core packages
remain protected. Package availability and dependencies require later APT checks.
"""
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class Profile:
    title: str
    title_ar: str
    packages: tuple
    external: tuple = ()


CORE = frozenset(("task-kde-desktop", "live-boot", "live-config",
                  "network-manager", "firefox-esr", "plymouth",
                  "python3-pyqt6", "clamav", "clamav-freshclam",
                  "xdg-utils", "desktop-file-utils", "breeze-icon-theme",
                  "hicolor-icon-theme", "librsvg2-bin", "fonts-dejavu-core"))

PROFILES = MappingProxyType({
    "everyday": Profile("Everyday", "الاستخدام اليومي", ("nemo", "playerctl", "vlc")),
    "office": Profile("Office", "الأعمال المكتبية", ("libreoffice", "okular"),
                      ("Microsoft Office: separately licensed Windows guest",)),
    "gaming": Profile("Gaming", "الألعاب", ("gamemode", "mangohud", "mesa-vulkan-drivers"),
                      ("Steam and Proton: availability and licensing check required",)),
    "development": Profile("Development", "التطوير", ("git", "build-essential", "python3-venv")),
    "creative": Profile("Creative / Media", "التصميم والوسائط", ("blender", "gimp", "krita", "kdenlive")),
    "android": Profile("Android", "أندرويد", ("adb", "apksigner", "default-jre"),
                       ("Waydroid: separately verified runtime and Android image",)),
    "windows": Profile("Windows compatibility", "توافق ويندوز",
                       ("wine", "wine64", "qemu-system-x86", "qemu-utils",
                        "libvirt-clients", "libvirt-daemon-system", "libvirt-daemon-driver-qemu",
                        "virt-viewer", "ovmf", "xorriso"),
                       ("Windows: user-provided licensed installation media",)),
    "cybersecurity": Profile("Cybersecurity Lab", "معمل الأمن السيبراني",
                             ("lynis", "gnupg", "openssl", "aide", "clamav", "clamav-freshclam"),
                             ("Authorized defensive practice only; isolated lab setup planned",)),
})


def validate_selection(selection):
    if not isinstance(selection, (list, tuple)):
        raise ValueError("Profile selection must be a list or tuple")
    if len(selection) > len(PROFILES):
        raise ValueError("Too many profile selections")
    if any(type(item) is not str or item not in PROFILES for item in selection):
        raise ValueError("Unknown installation profile")
    if len(set(selection)) != len(selection):
        raise ValueError("Duplicate profile selection")
    return tuple(key for key in PROFILES if key in selection)


def plan(selection, installed=()):
    """Return requested package names and known installed intersection.

    Installed names must come from a trusted package status reader, not user claims.
    No removals, shell commands, network calls, or dependency estimates are performed.
    """
    chosen = validate_selection(selection)
    packages = set(CORE)
    external = []
    for key in chosen:
        profile = PROFILES[key]
        packages.update(profile.packages)
        external.extend(profile.external)
    present = packages.intersection(installed)
    return {"profiles": chosen, "core": tuple(sorted(CORE)),
            "requested": tuple(sorted(packages)),
            "already_installed": tuple(sorted(present)),
            "missing": tuple(sorted(packages-present)),
            "external_requirements": tuple(external)}
