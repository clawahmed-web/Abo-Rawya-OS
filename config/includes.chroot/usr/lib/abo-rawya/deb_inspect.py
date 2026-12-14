"""Metadata review using dpkg-deb, never installs or runs maintainer scripts."""
import subprocess,shutil
from pathlib import Path
from launch_plan import inspect_file
def inspect_deb(path,runner=subprocess.run,finder=shutil.which):
    p,header=inspect_file(path)
    if p.suffix.lower()!=".deb" or header!=b"!<arch>\n":raise ValueError("Not a Debian archive")
    tool=finder("dpkg-deb")
    if not tool:raise FileNotFoundError("dpkg-deb unavailable")
    result=runner([tool,"--field",str(p),"Package","Version","Architecture","Depends"],capture_output=True,text=True,timeout=15,check=False)
    if result.returncode:raise ValueError("Unable to read Debian metadata")
    return result.stdout[:16384]
