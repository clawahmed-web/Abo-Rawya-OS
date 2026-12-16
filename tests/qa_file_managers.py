"""Run the real installed file managers under disposable X11/DBus sessions.

Run as a regular user via xvfb-run and dbus-run-session. No host defaults changed.
"""
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from file_manager import available,launch_plan,set_default,MANAGERS
from preferences import save,load


def command(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, timeout=10, check=True, **kwargs).stdout.strip()


def main():
    if os.geteuid()==0 or not os.environ.get("DISPLAY") or not os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        raise RuntimeError("Use a regular user, disposable X11 and D-Bus session")
    manager=sys.argv[1]
    if manager not in ("dolphin","nemo") or not available(manager):
        raise RuntimeError("Expected an installed file manager")
    out=Path(sys.argv[2]).absolute();out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rawya-manager-") as tmp:
        root=Path(tmp)
        folder=root/("Rawya-"+manager+"-preview");folder.mkdir()
        (folder/"Sample document.txt").write_text("Rawya test fixture",encoding="utf-8")
        for name in ("Photos","Projects","Music"):(folder/name).mkdir()
        env=dict(os.environ,HOME=str(root),XDG_CONFIG_HOME=str(root/"config"),
                 XDG_DATA_HOME=str(root/"data"),XDG_CACHE_HOME=str(root/"cache"),
                 QT_QPA_PLATFORM="xcb",GDK_BACKEND="x11",LC_ALL="C.UTF-8",
                 XDG_CURRENT_DESKTOP="RawyaTest",XDG_CONFIG_DIRS=str(root/"config"),
                 XDG_DATA_DIRS="/usr/local/share:/usr/share")
        for key in ("XDG_CONFIG_HOME","XDG_DATA_HOME","XDG_CACHE_HOME"):Path(env[key]).mkdir()
        # Use real xdg-mime in a disposable per-user config. The runner injection
        # only isolates environment; it does not simulate the command or output.
        def isolated_runner(args,**kwargs):
            return subprocess.run(args,env=env,**kwargs)
        other="nemo" if manager=="dolphin" else "dolphin"
        prefs=root/"config"/"abo-rawya"/"preferences.json"
        for choice in (other,manager):
            assert set_default(choice,runner=isolated_runner)==choice
            assert command(["xdg-mime","query","default","inode/directory"],env=env)==MANAGERS[choice]
            values=load(prefs);values["file_manager"]=choice;save(values,prefs)
            assert load(prefs)["file_manager"]==choice
        print("PASS: real xdg-mime switches both defaults; saved Rawya choice matches "+manager)
        program,args=launch_plan(load(prefs)["file_manager"],folder)
        log=out/(manager+".log")
        with log.open("w") as stream:
            process=subprocess.Popen([program,*args],env=env,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                deadline=time.monotonic()+45;window=None
                while time.monotonic()<deadline:
                    try:
                        ids=command(["xdotool","search","--onlyvisible","--class",manager]).splitlines()
                    except subprocess.CalledProcessError:ids=[]
                    for candidate in ids:
                        if not candidate.isdecimal():continue
                        try:title=command(["xdotool","getwindowname",candidate])
                        except subprocess.CalledProcessError:continue
                        if folder.name in title:
                            window=candidate;break
                    if window:break
                    time.sleep(.5)
                if window is None:raise RuntimeError("No visible "+manager+" window displaying fixture folder; see "+str(log))
                command(["xdotool","windowsize",window,"900","600"])
                time.sleep(2)
                image=out/(manager+".png")
                command(["import","-window",window,str(image)])
                details=command(["identify","-format","%w %h %k",str(image)]).split()
                width,height,colors=map(int,details)
                if width<400 or height<250 or colors<16:raise RuntimeError("Screenshot is empty or implausibly small")
                wm=command(["xprop","-id",window,"WM_CLASS"])
                if not re.search(manager,wm,re.I):raise RuntimeError("Unexpected window class")
                print(f"PASS: actual {manager} window, fixture folder title, {width}x{height}, {colors} colors")
            finally:
                try:os.killpg(process.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid,signal.SIGKILL);process.wait()


if __name__=="__main__":main()
