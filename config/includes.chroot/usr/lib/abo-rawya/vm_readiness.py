"""Read-only host readiness checks. Missing hardware is not emulated."""
from dataclasses import dataclass
from pathlib import Path
import os,shutil
@dataclass(frozen=True)
class Readiness:
    tools:tuple[tuple[str,bool],...]
    kvm_present:bool
    kvm_access:bool
    ram_mib:int|None
    free_gib:int|None
def inspect_host(finder=shutil.which,dev=Path("/dev/kvm"),meminfo=Path("/proc/meminfo"),storage=None,access=os.access,disk_usage=shutil.disk_usage):
    tools=tuple((name,bool(finder(name))) for name in ("virsh","virt-viewer","qemu-system-x86_64"))
    present=dev.exists()
    ram=None
    try:
        for line in meminfo.read_text().splitlines():
            fields=line.split()
            if len(fields)==3 and fields[0]=="MemTotal:" and fields[2]=="kB":
                value=int(fields[1])
                if value>0:ram=value//1024
                break
    except (OSError,ValueError):pass
    try:free=disk_usage(storage or Path.home()).free//(1024**3)
    except OSError:free=None
    return Readiness(tools,present,present and access(dev,os.R_OK|os.W_OK),ram,free)
def describe(info):
    lines=[f"{name}: {'found' if ok else 'missing'}" for name,ok in info.tools]
    lines.append("KVM: "+("accessible" if info.kvm_access else "not accessible" if info.kvm_present else "not present"))
    lines.append("Host RAM: "+(f"{info.ram_mib} MiB" if info.ram_mib is not None else "unknown"))
    lines.append("Free home filesystem: "+(f"{info.free_gib} GiB" if info.free_gib is not None else "unknown"))
    lines.append("These checks do not verify Windows boot, GPU passthrough or app compatibility.")
    return "\n".join(lines)
