"""Portable Windows trial launcher. Only the bundled ISO and managed image are used."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def bundle_root():
    return Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


ASSETS=("rawya.iso","vmlinuz","initrd.img","persistence-template.qcow2")
SOURCE="4ecde86c8700ede0ee6fd8375daeea3700f95663"


def verify_bundle(root):
    root=Path(root)
    manifest=json.loads((root/"vm-assets.json").read_text())
    if manifest.get("source_commit")!=SOURCE or set(manifest.get("sha256",{}))!=set(ASSETS):
        raise ValueError("Wrong checkpoint or missing asset manifest")
    for name in ASSETS:
        path=root/name
        if path.is_symlink() or not path.is_file() or sha256(path)!=manifest["sha256"][name]:
            raise ValueError("Asset integrity check failed: "+name)


def persistent_disk(root, storage):
    storage=Path(storage)
    storage.mkdir(parents=True,exist_ok=True)
    if storage.is_symlink() or (hasattr(storage,"is_junction") and storage.is_junction()):
        raise ValueError("Storage must not be redirected")
    disk=storage/"rawya-150-persistence.qcow2"
    if disk.is_symlink() or (hasattr(disk,"is_junction") and disk.is_junction()):
        raise ValueError("Unexpected storage redirect")
    if disk.exists():
        if not disk.is_file():raise ValueError("Invalid persistence disk")
        return disk
    if shutil.disk_usage(storage).free<13*1024**3:
        raise ValueError("At least 13 GiB free space recommended for the persistent disk")
    created=False
    try:
        with (Path(root)/"persistence-template.qcow2").open("rb") as src, disk.open("xb") as dst:
            created=True
            shutil.copyfileobj(src,dst)
    except BaseException:
        if created:disk.unlink(missing_ok=True)
        raise
    return disk


def command(root, ram, cores, disk=None, serial=None):
    root=Path(root).resolve()
    if type(ram) is not int or ram not in (4096,6144,8192) or type(cores) is not int or cores not in (2,4):
        raise ValueError("Invalid VM resources")
    engine=root/"qemu"/"bin"/"qemu-system-x86_64.exe"
    if not engine.is_file():raise ValueError("Bundled QEMU is missing")
    args=[str(engine),"-L",str(root/"qemu"/"share"/"qemu"),"-machine","q35",
          "-accel","tcg","-m",str(ram),"-smp",str(cores),"-nic","none",
          "-cdrom",str(root/"rawya.iso"),"-kernel",str(root/"vmlinuz"),
          "-initrd",str(root/"initrd.img"),"-no-reboot"]
    boot="boot=live components"
    if disk is not None:
        disk=Path(disk).resolve(strict=True)
        if not disk.is_file() or disk.name!="rawya-150-persistence.qcow2":
            raise ValueError("Invalid managed persistence image")
        # QEMU option-list commas must be escaped.
        args+=["-drive","file="+str(disk).replace(",",",,")+",format=qcow2,if=virtio"]
        boot+=" persistence"
    else:
        args+=["-snapshot"]
    if serial is not None:
        args+=["-display","none","-monitor","none","-serial","file:"+str(serial)]
        boot+=" console=ttyS0 systemd.show_status=1 systemd.log_target=console"
    return args+["-append",boot]


def main():
    import tkinter as tk
    from tkinter import messagebox
    import threading
    root=tk.Tk();root.title("Abo Rawya OS — VM Launcher")
    root.geometry("620x360")
    bundle=bundle_root()
    tk.Label(root,text="Abo Rawya OS | Checkpoint 150",font=("Segoe UI",19,"bold")).pack(pady=12)
    tk.Label(root,text="No physical disks, host folders or network are attached.").pack()
    mode=tk.StringVar(value="temporary")
    tk.Radiobutton(root,text="Temporary trial — discard changes",variable=mode,value="temporary").pack(anchor="w",padx=35)
    tk.Radiobutton(root,text="Persistent trial — retain changes in a local virtual disk",variable=mode,value="persistent").pack(anchor="w",padx=35)
    ram=tk.IntVar(value=4096);cores=tk.IntVar(value=2)
    row=tk.Frame(root);row.pack(pady=10)
    tk.Label(row,text="RAM (MB)").pack(side="left");tk.OptionMenu(row,ram,4096,6144,8192).pack(side="left")
    tk.Label(row,text="CPU cores").pack(side="left");tk.OptionMenu(row,cores,2,4).pack(side="left")
    status=tk.StringVar(value="Ready to verify bundled files")
    tk.Label(root,textvariable=status,wraplength=570).pack(pady=12)
    def done(text):
        status.set(text);start.config(state="normal")
    def launch():
        selected=mode.get();memory=ram.get();cpu=cores.get()
        if not messagebox.askyesno("Confirm VM","Start "+selected+" isolated trial?"):return
        start.config(state="disabled");status.set("Verifying files and preparing VM...")
        def worker():
            try:
                verify_bundle(bundle)
                disk=None
                if selected=="persistent":
                    disk=persistent_disk(bundle,Path(os.environ["LOCALAPPDATA"])/"AboRawya"/"VM150")
                args=command(bundle,memory,cpu,disk)
                proc=subprocess.Popen(args,cwd=bundle,shell=False)
                root.after(0,lambda:status.set("VM running — close its window to return"))
                code=proc.wait()
                root.after(0,lambda:done("VM closed (exit "+str(code)+")"))
            except (OSError,ValueError,KeyError) as exc:
                msg=str(exc);root.after(0,lambda:done(msg))
        threading.Thread(target=worker,daemon=True).start()
    start=tk.Button(root,text="Start VM",command=launch);start.pack(pady=8)
    root.mainloop()


if __name__=="__main__":
    if "--verify-bundle" in sys.argv:
        verify_bundle(bundle_root())
    else:
        main()
