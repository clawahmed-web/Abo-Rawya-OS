"""Manage explicitly selected existing local libvirt guests; never creates or installs Windows."""
from dataclasses import dataclass
import os,shutil,subprocess,uuid
URIS=("qemu:///session","qemu:///system")
@dataclass(frozen=True)
class Guest:
    uuid:str
    name:str
    state:str
def canonical_id(value):
    try:return str(uuid.UUID(value))
    except (ValueError,TypeError,AttributeError) as e:raise ValueError("Invalid guest UUID") from e
def query(uri,args,finder=shutil.which,runner=subprocess.run):
    if uri not in URIS:raise ValueError("Only local libvirt connections are allowed")
    exe=finder("virsh")
    if not exe:raise FileNotFoundError("Install libvirt-clients to manage existing guests")
    result=runner([exe,"--connect",uri,*args],capture_output=True,text=True,timeout=8,check=False,env=dict(os.environ,LC_ALL="C"))
    if result.returncode:raise ValueError("libvirt request failed: "+result.stderr[:500].strip())
    return result.stdout
def guests(uri,finder=shutil.which,runner=subprocess.run):
    run=lambda args:query(uri,args,finder,runner)
    ids=run(["list","--all","--uuid"]).split()
    if len(ids)>32:raise ValueError("Too many guests; use your VM manager")
    output=[]
    for value in ids:
        key=canonical_id(value)
        output.append(Guest(key,run(["domname",key]).strip()[:160],run(["domstate",key]).strip()[:80]))
    return tuple(output)
def start_guest(uri,key,finder=shutil.which,runner=subprocess.run):
    key=canonical_id(key)
    if query(uri,["domstate",key],finder,runner).strip()!="shut off":raise ValueError("Only a shut-off guest can be started")
    query(uri,["start",key],finder,runner)
def shutdown_guest(uri,key,finder=shutil.which,runner=subprocess.run):
    key=canonical_id(key)
    if query(uri,["domstate",key],finder,runner).strip()!="running":raise ValueError("Only a running guest can be shut down")
    query(uri,["shutdown",key],finder,runner)

def console_plan(uri,key,finder=shutil.which,runner=subprocess.run):
    """Return arguments for the selected local guest, never a remote URI."""
    key=canonical_id(key)
    if query(uri,["domstate",key],finder,runner).strip()!="running":
        raise ValueError("Start the selected guest before opening its console")
    tool=finder("virt-viewer")
    if not tool:raise FileNotFoundError("Install virt-viewer to open the guest display")
    return tool,("--connect",uri,key)
