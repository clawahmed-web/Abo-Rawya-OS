"""Read-only Waydroid availability and session status."""
from dataclasses import dataclass
import shutil,subprocess
@dataclass(frozen=True)
class AndroidSession:
    installed:bool
    running:bool
    detail:str

def probe(finder=shutil.which,runner=subprocess.run):
    tool=finder("waydroid")
    if not tool:return AndroidSession(False,False,"Waydroid not installed")
    try:
        result=runner([tool,"status"],capture_output=True,text=True,timeout=3,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return AndroidSession(True,False,"Waydroid status unavailable")
    fields={}
    for line in result.stdout[:8192].splitlines():
        key,sep,value=line.partition(":")
        if sep:fields[key.strip().lower()]=value.strip().upper()
    running=result.returncode==0 and fields.get("session")=="RUNNING" and fields.get("container")=="RUNNING"
    return AndroidSession(True,running,"Waydroid session and container running" if running else "Waydroid detected; running session not confirmed")
