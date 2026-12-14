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

def install_plan(path,finder=shutil.which,runner=subprocess.run):
    from pathlib import Path
    from android_review import review_apk
    review_apk(path)
    if not probe(finder,runner).running:raise ValueError("Start a configured Waydroid session before installation")
    tool=finder("waydroid")
    if not tool:raise FileNotFoundError("Waydroid unavailable")
    return tool,("app","install",str(Path(path).absolute()))

def desktop_plan(finder=shutil.which,runner=subprocess.run):
    session=probe(finder,runner)
    if not session.running:raise ValueError(session.detail)
    tool=finder("waydroid")
    if not tool:raise FileNotFoundError("Waydroid unavailable")
    return tool,("show-full-ui",)

import re
PACKAGE=re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+\Z")
@dataclass(frozen=True)
class AndroidApp:
    name:str
    package:str

def parse_apps(text):
    apps={}
    name=""
    for line in text[:131072].splitlines():
        key,sep,value=line.partition(":")
        if not sep:continue
        value=value.strip()
        if key.strip().lower()=="name":name=value[:160]
        elif key.strip().lower()=="package":
            if PACKAGE.fullmatch(value):
                apps[value]=AndroidApp(name or value,value)
            name=""
            if len(apps)>=500:break
    return tuple(sorted(apps.values(),key=lambda a:(a.name.casefold(),a.package)))

def list_apps(finder=shutil.which,runner=subprocess.run):
    if not probe(finder,runner).running:raise ValueError("Android session not running")
    tool=finder("waydroid")
    if not tool:raise FileNotFoundError("Waydroid unavailable")
    result=runner([tool,"app","list"],capture_output=True,text=True,timeout=10,check=False)
    if result.returncode:raise ValueError("Unable to list Android applications")
    return parse_apps(result.stdout)

def app_launch_plan(package,finder=shutil.which,runner=subprocess.run):
    if not isinstance(package,str) or not PACKAGE.fullmatch(package):raise ValueError("Invalid Android package identifier")
    if not probe(finder,runner).running:raise ValueError("Android session not running")
    tool=finder("waydroid")
    if not tool:raise FileNotFoundError("Waydroid unavailable")
    return tool,("app","launch",package)

def session_plan(action,finder=shutil.which,runner=subprocess.run):
    if action not in ("start","stop"):raise ValueError("Unsupported session action")
    state=probe(finder,runner)
    if not state.installed:raise ValueError(state.detail)
    if action=="start" and state.running:raise ValueError("Android session already running")
    if action=="stop" and not state.running:raise ValueError("Running session not confirmed")
    tool=finder("waydroid")
    if not tool:raise FileNotFoundError("Waydroid unavailable")
    return tool,("session",action)
