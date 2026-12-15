"""Define a new local guest without replacing existing names or starting it."""
import tempfile
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET
from windows_vm import query

def define_new(uri,xml,run=query):
    root=ET.fromstring(xml)
    name=root.findtext("name")
    if not name or root.tag!="domain" or root.find("uuid") is not None:
        raise ValueError("Expected a new guest definition")
    if name in run(uri,["list","--all","--name"]).splitlines():
        raise ValueError("Guest name already exists")
    key=str(uuid.uuid4())
    ET.SubElement(root,"uuid").text=key
    with tempfile.TemporaryDirectory(prefix="rawya-vm-") as directory:
        path=Path(directory)/"guest.xml"
        path.write_text(ET.tostring(root,encoding="unicode"),encoding="utf-8")
        run(uri,["define","--validate",str(path)])
    if run(uri,["domuuid",name]).strip()!=key:
        raise ValueError("Guest definition could not be confirmed; inspect libvirt before retrying")
    return key
