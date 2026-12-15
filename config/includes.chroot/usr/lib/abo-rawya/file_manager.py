"""Explicit per-user directory association; no desktop takeover or package changes."""
import os
import shutil
import subprocess
from pathlib import Path

MANAGERS = {"dolphin": "org.kde.dolphin.desktop", "nemo": "nemo.desktop"}
MIME = "inode/directory"


def available(manager, *, finder=shutil.which, applications=Path("/usr/share/applications")):
    return manager in MANAGERS and bool(finder(manager)) and (applications / MANAGERS[manager]).is_file()


def set_default(manager, *, finder=shutil.which, runner=subprocess.run,
                applications=Path("/usr/share/applications")):
    if not available(manager, finder=finder, applications=applications):
        raise ValueError("Selected file manager is not installed")
    if os.geteuid() == 0:
        raise ValueError("Choose the default as your regular desktop user")
    tool = finder("xdg-mime")
    if not tool:
        raise ValueError("xdg-mime is not installed")
    def invoke(args):
        result = runner([tool, *args], capture_output=True, text=True, timeout=15, check=False)
        if result.returncode != 0:
            raise ValueError("File manager association failed: " + result.stderr[:300])
        return result.stdout.strip()
    invoke(["default", MANAGERS[manager], MIME])
    if invoke(["query", "default", MIME]) != MANAGERS[manager]:
        raise ValueError("Desktop did not confirm the requested association")
    return manager
