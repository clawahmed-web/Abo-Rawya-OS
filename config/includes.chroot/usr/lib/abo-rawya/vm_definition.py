"""Build a reviewable libvirt Windows guest definition without defining or starting it."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from vm_firmware import discover_secure
from vm_resources import Plan

def build_xml(name,plan,disk,iso,firmware=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}",name):
        raise ValueError("Invalid guest name")
    if not isinstance(plan,Plan) or not 4096<=plan.ram_mib<=8192 or not 2<=plan.vcpus<=4 or not 64<=plan.disk_gib<=128:
        raise ValueError("Invalid guest resource plan")
    disk,iso=Path(disk),Path(iso)
    if not all(p.is_absolute() and p.is_file() for p in (disk,iso)) or disk.resolve()==iso.resolve():
        raise ValueError("Distinct existing local disk and ISO required")
    firmware=firmware or discover_secure()
    root=ET.Element("domain",type="kvm")
    ET.SubElement(root,"name").text=name
    ET.SubElement(root,"memory",unit="MiB").text=str(plan.ram_mib)
    ET.SubElement(root,"vcpu").text=str(plan.vcpus)
    os=ET.SubElement(root,"os")
    ET.SubElement(os,"type",arch="x86_64",machine="q35").text="hvm"
    ET.SubElement(os,"loader",readonly="yes",secure="yes",type="pflash").text=str(firmware.code)
    ET.SubElement(os,"nvram",template=str(firmware.variables))
    ET.SubElement(os,"boot",dev="cdrom")
    ET.SubElement(os,"boot",dev="hd")
    features=ET.SubElement(root,"features")
    for tag in ("acpi","apic"):ET.SubElement(features,tag)
    ET.SubElement(features,"smm",state="on")
    devices=ET.SubElement(root,"devices")
    for path,kind,fmt,target in ((disk,"disk","qcow2","sda"),(iso,"cdrom","raw","sdb")):
        dev=ET.SubElement(devices,"disk",type="file",device=kind)
        ET.SubElement(dev,"driver",name="qemu",type=fmt)
        ET.SubElement(dev,"source",file=str(path))
        ET.SubElement(dev,"target",dev=target,bus="sata")
        if kind=="cdrom":ET.SubElement(dev,"readonly")
    # Use libvirt's NAT network and an emulated Intel NIC supported by
    # common Windows inbox drivers; no host bridge or physical LAN exposure.
    interface=ET.SubElement(devices,"interface",type="network")
    ET.SubElement(interface,"source",network="default")
    ET.SubElement(interface,"model",type="e1000e")
    ET.SubElement(interface,"link",state="up")
    tpm=ET.SubElement(devices,"tpm",model="tpm-crb")
    ET.SubElement(tpm,"backend",type="emulator",version="2.0")
    ET.SubElement(devices,"graphics",type="vnc",autoport="yes",listen="127.0.0.1")
    return ET.tostring(root,encoding="unicode")
