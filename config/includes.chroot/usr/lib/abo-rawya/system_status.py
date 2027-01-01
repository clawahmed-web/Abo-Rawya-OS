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
    memory_free_gb:float|None=None
    memory_total_gb:float|None=None
    disk_free_gb:float|None=None
    disk_total_gb:float|None=None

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

def read_status(proc=Path("/proc"),power=Path("/sys/class/power_supply"),disk="/"):
    def read(name):
        try:return (Path(proc)/name).read_text(encoding="ascii")
        except (OSError,UnicodeError):return ""
    meminfo=read("meminfo")
    free_ram,total_ram=memory_facts(meminfo)
    disk_free,disk_total=disk_facts(disk)
    return Status(memory_percent(meminfo),uptime_seconds(read("uptime")),*battery_status(power),
                  memory_free_gb=free_ram,memory_total_gb=total_ram,
                  disk_free_gb=disk_free,disk_total_gb=disk_total)
def label(status,language=None):
    from localization import translate,digits
    t=lambda key:translate(key,language)
    num=lambda value:digits(value,language)
    mem=t("status_ram_unknown") if status.memory_percent is None else t("status_ram").format(value=num(status.memory_percent))
    up=t("status_up_unknown") if status.uptime_seconds is None else t("status_up").format(hours=num(status.uptime_seconds//3600),minutes=num((status.uptime_seconds//60)%60))
    parts=[mem,up]
    if status.battery_percent is not None:parts.append(t("status_battery").format(value=num(status.battery_percent))+(t("status_charging") if status.charging else ""))
    return " · ".join(parts)


def memory_facts(text):
    """Free and total memory in GB, from the same lines the percentage reads.

    Nothing is guessed: a line that is missing or in another unit is left out and
    the answer says None, so the bar can say "غير معروف" instead of a wrong number.
    """
    values={}
    for line in text.splitlines():
        key,sep,value=line.partition(":")
        if sep and key in ("MemTotal","MemAvailable"):
            parts=value.split()
            if len(parts)!=2 or parts[1]!="kB":continue
            try:values[key]=int(parts[0])
            except ValueError:continue
    total=values.get("MemTotal",0);available=values.get("MemAvailable",-1)
    if total<=0 or not 0<=available<=total:return None,None
    return round(available/1048576,1),round(total/1048576,1)


def cpu_times(text):
    """(busy, total) jiffies for the first cpu line, or None when unreadable."""
    for line in text.splitlines():
        if not line.startswith("cpu "):continue
        parts=line.split()[1:]
        try:numbers=[int(part) for part in parts]
        except ValueError:return None
        if len(numbers)<4:return None
        idle=numbers[3]+(numbers[4] if len(numbers)>4 else 0)
        total=sum(numbers)
        if total<=0:return None
        return total-idle,total
    return None


# Two readings taken a moment apart say nothing: one jiffy of noise reads as 100%.
# A share is only reported when the window is at least this many jiffies long.
MINIMUM_CPU_WINDOW = 50


def cpu_percent(before,after,minimum=MINIMUM_CPU_WINDOW):
    """Busy share between two cpu_times readings, as a whole percentage."""
    if before is None or after is None:return None
    try:
        (busy_before,total_before),(busy_after,total_after)=before,after
    except (TypeError,ValueError):return None
    grown=total_after-total_before;busy=busy_after-busy_before
    if grown<minimum or busy<0:return None
    return max(0,min(100,round(100*busy/grown)))


def disk_facts(path="/",usage=None):
    """Free and total space in GB for one mount, or None when it cannot be read."""
    import shutil
    try:
        used,free,total=(usage or shutil.disk_usage(path))
    except (OSError,ValueError):
        return None,None
    if total<=0:return None,None
    return round(free/1073741824,1),round(total/1073741824,1)


def network_bytes(text):
    """Bytes received and sent per interface, from /proc/net/dev."""
    seen={}
    for line in text.splitlines():
        name,sep,rest=line.partition(":")
        if not sep:continue
        name=name.strip()
        if not name or name=="Inter-|   Receive":continue
        parts=rest.split()
        if len(parts)<9:continue
        try:
            received,sent=int(parts[0]),int(parts[8])
        except ValueError:continue
        if received<0 or sent<0:continue
        seen[name]=(received,sent)
    return seen


def network_rate(before,after,seconds):
    """Bytes per second between two network_bytes readings, per interface."""
    if not isinstance(before,dict) or not isinstance(after,dict):return {}
    if not isinstance(seconds,(int,float)) or isinstance(seconds,bool) or seconds<=0:return {}
    rates={}
    for name,(received,sent) in after.items():
        if name not in before:continue
        was_received,was_sent=before[name]
        grew_received=received-was_received;grew_sent=sent-was_sent
        if grew_received<0 or grew_sent<0:continue
        rates[name]=(round(grew_received/seconds),round(grew_sent/seconds))
    return rates


def disk_sectors(text):
    """Sectors read and written per block device, from /proc/diskstats."""
    seen={}
    for line in text.splitlines():
        parts=line.split()
        if len(parts)<10:continue
        name=parts[2]
        if not name or name.startswith("loop") or name.startswith("ram"):continue
        try:
            read,written=int(parts[5]),int(parts[9])
        except ValueError:continue
        if read<0 or written<0:continue
        seen[name]=(read,written)
    return seen


def disk_rate(before,after,seconds,sector_bytes=512):
    """Bytes per second read and written per device between two readings."""
    if not isinstance(before,dict) or not isinstance(after,dict):return {}
    if not isinstance(seconds,(int,float)) or isinstance(seconds,bool) or seconds<=0:return {}
    if type(sector_bytes) is not int or sector_bytes<=0:return {}
    rates={}
    for name,(read,written) in after.items():
        if name not in before:continue
        was_read,was_written=before[name]
        grew_read=read-was_read;grew_written=written-was_written
        if grew_read<0 or grew_written<0:continue
        rates[name]=(round(grew_read*sector_bytes/seconds),round(grew_written*sector_bytes/seconds))
    return rates


def brightness_percent(value,max_value):
    """A backlight reading as a whole percentage, or None when it makes no sense."""
    try:
        level,top=int(str(value).strip()),int(str(max_value).strip())
    except (TypeError,ValueError):return None
    if top<=0 or level<0 or level>top:return None
    return round(100*level/top)


def brightness(path=Path("/sys/class/backlight")):
    """The first backlight the machine reports, as a percentage."""
    try:
        entries=sorted(Path(path).glob("*"))
    except OSError:return None
    for entry in entries:
        try:
            value=(entry/"brightness").read_text(encoding="ascii")
            top=(entry/"max_brightness").read_text(encoding="ascii")
        except (OSError,UnicodeError):continue
        answer=brightness_percent(value,top)
        if answer is not None:return answer
    return None
