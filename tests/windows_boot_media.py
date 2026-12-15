"""Validate user-supplied Windows installation media without modifying it."""
import hashlib
import pathlib
import subprocess
import sys

def validate(path, expected):
    path = pathlib.Path(path).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() != ".iso":
        raise ValueError("A regular ISO file is required")
    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected.lower()):
        raise ValueError("Expected official SHA256 is required")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected.lower():
        raise ValueError("ISO SHA256 mismatch")
    listing = subprocess.run(["xorriso", "-indev", str(path), "-find", "/", "-type", "f", "-exec", "lsdl", "--"], capture_output=True, text=True, check=True, timeout=120).stdout.lower()
    if "/efi/boot/bootx64.efi" not in listing or "/sources/boot.wim" not in listing:
        raise ValueError("Windows x64 installer boot files missing")
    return path

if __name__ == "__main__":
    print(validate(sys.argv[1], sys.argv[2]))
