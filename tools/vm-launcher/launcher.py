"""Windows host-side Live trial. No physical disk or host shares."""
import hashlib
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox


def command(engine, iso, ram, cores):
    engine, iso = Path(engine).resolve(strict=True), Path(iso).resolve(strict=True)
    if not engine.is_file() or engine.name.lower() != "qemu-system-x86_64.exe":
        raise ValueError("Select the QEMU x86_64 executable")
    if not iso.is_file() or iso.suffix.lower() != ".iso":
        raise ValueError("Select an ISO file")
    if ram not in (2048,4096,6144,8192) or cores not in (2,4):
        raise ValueError("Invalid resource allocation")
    return [str(engine),"-machine","q35","-m",str(ram),"-smp",str(cores),
            "-cdrom",str(iso),"-boot","d","-nic","none","-snapshot","-no-reboot"]


def verify(iso, expected):
    h=hashlib.sha256()
    with open(iso,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    if h.hexdigest()!=expected.strip().lower():
        raise ValueError("ISO checksum mismatch")


def main():
    root=tk.Tk();root.title("Abo Rawya VM — temporary trial")
    fields={}
    for label in ("QEMU executable","ISO file","Expected SHA256"):
        tk.Label(root,text=label).pack()
        v=tk.StringVar();fields[label]=v
        tk.Entry(root,textvariable=v,width=65).pack()
        if label!="Expected SHA256":
            tk.Button(root,text="Browse",command=lambda v=v:v.set(filedialog.askopenfilename())).pack()
    ram=tk.IntVar(value=4096);cores=tk.IntVar(value=2)
    tk.Label(root,text="RAM (MB)").pack();tk.OptionMenu(root,ram,2048,4096,6144,8192).pack()
    tk.Label(root,text="CPU cores").pack();tk.OptionMenu(root,cores,2,4).pack()
    def launch():
        try:
            args=command(fields["QEMU executable"].get(),fields["ISO file"].get(),ram.get(),cores.get())
            verify(fields["ISO file"].get(),fields["Expected SHA256"].get())
            if messagebox.askyesno("Start trial","Start isolated Live VM? Changes are temporary."):
                subprocess.Popen(args,shell=False)
        except (OSError,ValueError) as exc:
            messagebox.showerror("Cannot launch",str(exc))
    tk.Button(root,text="Start temporary VM",command=launch).pack(pady=12)
    root.mainloop()


if __name__=="__main__":main()
