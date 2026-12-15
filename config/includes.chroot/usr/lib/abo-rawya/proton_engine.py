"""Optional installed Proton via umu-run. Compatibility, not a security sandbox."""
import os
import shutil
from pathlib import Path
from launch_plan import Plan
from wine_prefix import prefix_for, prefix_root


def review_proton(directory, *, finder=shutil.which):
    if not directory:
        raise ValueError("Select a trusted installed Proton directory")
    root = Path(directory)
    if not root.is_absolute():
        raise ValueError("Proton directory must be absolute")
    root = root.resolve(strict=True)
    if not root.is_dir() or not (root / "toolmanifest.vdf").is_file():
        raise ValueError("Installed Proton manifest missing")
    script = root / "proton"
    if not script.is_file() or not os.access(script, os.X_OK):
        raise ValueError("Installed Proton executable missing")
    launcher = finder("umu-run")
    if not launcher or not Path(launcher).is_absolute():
        raise ValueError("Install umu-launcher from a trusted source first")
    launcher = Path(launcher).resolve(strict=True)
    if not launcher.is_file() or not os.access(launcher, os.X_OK):
        raise ValueError("Invalid umu-run executable")
    return launcher, root


def proton_plan(path, directory, *, finder=shutil.which):
    launcher, root = review_proton(directory, finder=finder)
    return Plan(str(launcher), (str(Path(path).absolute()),), "Proton game: " + str(root))


def proton_environment(path, directory, inherited, *, finder=shutil.which, data_root=None):
    _, root = review_proton(directory, finder=finder)
    base = Path(data_root) if data_root is not None else prefix_root().parent / "proton"
    prefix = prefix_for(path, root=base)
    # Ignore inherited compatibility overrides, game IDs and injection settings.
    cleaned = {k: v for k, v in inherited.items()
               if not k.startswith(("PROTON", "STEAM_COMPAT", "UMU_", "WINE", "LD_", "DYLD_", "Steam", "STEAM_", "PYTHON"))
               and k not in ("GAMEID", "STORE", "DXVK_CONFIG_FILE", "VKD3D_CONFIG", "BASH_ENV", "ENV")}
    cleaned.update(WINEPREFIX=str(prefix), PROTONPATH=str(root), GAMEID="umu-default",
                   PROTON_VERB="waitforexitandrun", PROTONFIXES_DISABLE="1",
                   UMU_RUNTIME_UPDATE="0")
    return cleaned
