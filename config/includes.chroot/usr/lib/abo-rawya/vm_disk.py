"""Create only a new sparse QCOW2 file, never touch physical disks or existing images."""
from pathlib import Path
import os,shutil,subprocess,tempfile,json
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
