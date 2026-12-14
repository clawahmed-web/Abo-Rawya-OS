from pathlib import Path
from dataclasses import dataclass
@dataclass(frozen=True)
class Route:
    kind: str
    candidates: tuple
    note: str
ROUTES={
    ".exe":Route("Windows",("wine","windows-vm"),"Compatibility varies; confirm before launch."),
    ".msi":Route("Windows installer",("wine-msiexec","windows-vm"),"Installer may modify its isolated prefix."),
    ".apk":Route("Android",("waydroid",),"Requires a configured Android runtime."),
    ".xapk":Route("Android bundle",("android-bundle-import",),"Standalone APK export only; split APKs and OBB installation not implemented."),
    ".deb":Route("Debian package",("package-review",),"Review package and dependencies before installation."),
    ".rpm":Route("RPM package",("unsupported-native",),"Do not install RPM directly into Debian."),
    ".appimage":Route("Linux AppImage",("appimage",),"Run only after explicit confirmation."),
    ".jar":Route("Java",("java",),"Requires Java and explicit confirmation."),
    ".flatpakref":Route("Flatpak reference",("flatpak-review",),"Review origin before installation.")
}
def classify(path):
    return ROUTES.get(Path(path).suffix.lower(),Route("Unknown",(),"No supported runtime route."))
