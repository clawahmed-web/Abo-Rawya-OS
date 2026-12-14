"""Read-only local Linux status; unavailable values remain unknown."""
from dataclasses import dataclass
from pathlib import Path
from math import isfinite
@dataclass(frozen=True)
class Status:
    memory_percent:int|None
    uptime_seconds:int|None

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
def read_status(proc=Path("/proc")):
    def read(name):
        try:return (Path(proc)/name).read_text(encoding="ascii")
        except (OSError,UnicodeError):return ""
    return Status(memory_percent(read("meminfo")),uptime_seconds(read("uptime")))
def label(status):
    mem="RAM unavailable" if status.memory_percent is None else f"RAM {status.memory_percent}%"
    up="Uptime unavailable" if status.uptime_seconds is None else f"Up {status.uptime_seconds//3600}h {(status.uptime_seconds//60)%60}m"
    return mem+" · "+up
