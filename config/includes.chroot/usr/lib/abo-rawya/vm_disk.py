"""Create only a new sparse QCOW2 file, never touch physical disks or existing images."""
from pathlib import Path
import os,shutil,subprocess,tempfile,json,stat
from dataclasses import dataclass
GIB=1024**3
def create_disk(destination,size_gib,finder=shutil.which,runner=subprocess.run,disk_usage=shutil.disk_usage):
    if type(size_gib) is not int or not 64<=size_gib<=512:raise ValueError("Choose a virtual disk between 64 and 512 GiB")
    target=Path(destination).absolute()
    if target.suffix.lower()!=".qcow2":raise ValueError("Choose a new .qcow2 file")
    if target.exists() or target.is_symlink():raise FileExistsError(str(target))
    parent=target.parent.resolve(strict=True)
    if not parent.is_dir():raise ValueError("Destination folder missing")
    if disk_usage(parent).free<(size_gib+32)*GIB:raise ValueError("Insufficient free space including 32 GiB host reserve")
    tool=finder("qemu-img")
    if not tool:raise FileNotFoundError("qemu-img unavailable")
    target=parent/target.name
    with tempfile.TemporaryDirectory(prefix=".rawya-disk-",dir=parent) as folder:
        staged=Path(folder)/"disk.qcow2"
        runner([tool,"create","-f","qcow2",str(staged),f"{size_gib}G"],check=True,capture_output=True,timeout=30)
        info=runner([tool,"info","--output=json","-f","qcow2",str(staged)],check=True,capture_output=True,text=True,timeout=10)
        data=json.loads(info.stdout)
        if data.get("format")!="qcow2" or data.get("virtual-size")!=size_gib*GIB or data.get("backing-filename"):raise ValueError("Unexpected virtual disk metadata")
        os.chmod(staged,0o600)
        os.link(staged,target)
    return target

@dataclass(frozen=True)
class DiskInfo:
    path:Path
    size_gib:int
def inspect_disk(source,finder=shutil.which,runner=subprocess.run):
    path=Path(source).expanduser().absolute()
    if path.suffix.lower()!=".qcow2" or path.is_symlink() or not path.is_file():raise ValueError("Choose a standalone local QCOW2 file")
    # Read fixed QCOW2 header first, without following any backing file.
    with path.open("rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError("Not a regular image")
        header=f.read(104)
    if len(header)<72 or header[:4]!=b"QFI\xfb":raise ValueError("Invalid QCOW2 header")
    version=int.from_bytes(header[4:8],"big")
    if version not in (2,3) or int.from_bytes(header[8:16],"big") or int.from_bytes(header[16:20],"big"):raise ValueError("Backing images or unknown QCOW2 versions are not supported")
    # Version 3 incompatible feature bit 2 is external data file.
    if version==3 and (len(header)<104 or int.from_bytes(header[72:80],"big")&4):raise ValueError("External data files are not supported")
    tool=finder("qemu-img")
    if not tool:raise FileNotFoundError("qemu-img unavailable")
    result=runner([tool,"info","--output=json","-f","qcow2",str(path)],check=True,capture_output=True,text=True,timeout=10)
    data=json.loads(result.stdout)
    size=data.get("virtual-size")
    if data.get("format")!="qcow2" or data.get("backing-filename") or type(size) is not int or size%GIB or not 64<=size//GIB<=512:raise ValueError("Unsupported disk metadata or capacity")
    return DiskInfo(path,size//GIB)
