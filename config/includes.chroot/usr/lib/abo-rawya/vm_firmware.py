"""Read-only discovery of matching Debian OVMF firmware pairs."""
from pathlib import Path
from dataclasses import dataclass

@dataclass(frozen=True)
class Firmware:
    code: Path
    variables: Path

def discover(root=Path("/usr/share/OVMF")):
    root=Path(root)
    for code,variables in (
        ("OVMF_CODE_4M.fd","OVMF_VARS_4M.fd"),
        ("OVMF_CODE.fd","OVMF_VARS.fd"),
    ):
        paths=(root/code,root/variables)
        if all(p.is_file() and p.stat().st_size>0 for p in paths):
            return Firmware(*paths)
    raise ValueError("Matching OVMF firmware not found; install the Debian ovmf package")

def describe_firmware(root=Path("/usr/share/OVMF")):
    try:
        pair=discover(root)
        return f"UEFI firmware: {pair.code.name}; variable template: {pair.variables.name}. Read-only discovery; Secure Boot and guest boot not verified."
    except (ValueError,OSError) as exc:
        return str(exc)

def discover_secure(root=Path("/usr/share/OVMF")):
    """Find Secure Boot firmware and matching Microsoft-key variable template."""
    root=Path(root)
    for code,variables in (
        ("OVMF_CODE_4M.secboot.fd","OVMF_VARS_4M.ms.fd"),
        ("OVMF_CODE.secboot.fd","OVMF_VARS.ms.fd"),
    ):
        paths=(root/code,root/variables)
        if all(p.is_file() and p.stat().st_size>0 for p in paths):
            return Firmware(*paths)
    raise ValueError("Secure Boot firmware and enrolled-key template not found")

def describe_secure(root=Path("/usr/share/OVMF")):
    try:
        pair=discover_secure(root)
        return f"Secure Boot candidate: {pair.code.name}; {pair.variables.name}. Key enrollment and enforcement not verified."
    except (ValueError,OSError) as exc:
        return str(exc)
