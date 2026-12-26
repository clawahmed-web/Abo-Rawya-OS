"""Read-only local Linux status; unavailable values remain unknown."""
from dataclasses import dataclass
from pathlib import Path
from math import isfinite
@dataclass(frozen=True)
class Status:
    memory_percent:int|None
    uptime_seconds:int|None
    battery_percent:int|None=None
    charging:bool|None=None

def memory_percent(text):
    values={}
    for line in text.splitlines():
        key,sep,value=line.partition(":")
        if sep and key in ("MemTotal","MemAvailable"):
            parts=value.split()
            if len(parts)!=2 or parts[1]!="kB":continue
            try:values[key]=int(parts[0])
            except ValueError:continue
    total=values.get("MemTotal",0);available=values.get("MemAvailable",-1)
    if total<=0 or not 0<=available<=total:return None
    return round(100*(total-available)/total)
def uptime_seconds(text):
    try:
        n=float(text.split()[0])
        return int(n) if isfinite(n) and n>=0 else None
    except (ValueError,IndexError,OverflowError):return None
def battery_status(power=Path("/sys/class/power_supply")):
    entries=[]
    for path in sorted(Path(power).glob("*")):
        try:
            if (path/"type").read_text().strip()!="Battery":continue
            if (path/"present").exists() and (path/"present").read_text().strip()!="1":continue
            value=int((path/"capacity").read_text().strip())
            if not 0<=value<=100:continue
            state=(path/"status").read_text().strip()
            entries.append((value,state))
        except (OSError,ValueError):continue
    if not entries:return None,None
    states={s for _,s in entries}
    charging=True if "Charging" in states else False if states<={"Discharging","Full","Not charging"} else None
    return round(sum(v for v,_ in entries)/len(entries)),charging

def read_status(proc=Path("/proc"),power=Path("/sys/class/power_supply")):
    def read(name):
        try:return (Path(proc)/name).read_text(encoding="ascii")
        except (OSError,UnicodeError):return ""
    return Status(memory_percent(read("meminfo")),uptime_seconds(read("uptime")),*battery_status(power))
def label(status,language=None):
    from localization import translate,digits
    t=lambda key:translate(key,language)
    num=lambda value:digits(value,language)
    mem=t("status_ram_unknown") if status.memory_percent is None else t("status_ram").format(value=num(status.memory_percent))
    up=t("status_up_unknown") if status.uptime_seconds is None else t("status_up").format(hours=num(status.uptime_seconds//3600),minutes=num((status.uptime_seconds//60)%60))
    parts=[mem,up]
    if status.battery_percent is not None:parts.append(t("status_battery").format(value=num(status.battery_percent))+(t("status_charging") if status.charging else ""))
    return " · ".join(parts)
