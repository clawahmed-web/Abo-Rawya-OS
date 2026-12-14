import shutil
from runtime import classify
TOOLS={"wine":"wine","wine-msiexec":"wine","waydroid":"waydroid","java":"java","flatpak-review":"flatpak","windows-vm":"virsh"}
def inspect(path,which=shutil.which):
    route=classify(path)
    return {"kind":route.kind,"note":route.note,"candidates":[{"id":name,"available":bool(which(TOOLS[name])) if name in TOOLS else name=="appimage"} for name in route.candidates]}
