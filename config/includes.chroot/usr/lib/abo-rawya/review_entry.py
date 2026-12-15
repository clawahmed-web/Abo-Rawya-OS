"""File-manager entry: local EXE review only, never automatic execution."""
from pathlib import Path


def review_argument(args):
    if not args:
        return None
    if len(args) != 2 or args[0] != "--review-exe":
        raise ValueError("Expected one local EXE for review")
    path = Path(args[1])
    if not path.is_absolute() or path.suffix.lower() != ".exe":
        raise ValueError("Choose one absolute local EXE path")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Choose a regular EXE, not a symbolic link")
    return str(path)
