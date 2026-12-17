"""Match only the actual opt-in live desktop readiness diagnostic."""
import re

_READY = re.compile(rb"(?m)^(?:\[ *[0-9]+\.[0-9]+\] rawya-gui-probe\[[0-9]+\]: )?RAWYA_GUI_READY session=[^\s]+ type=(?:wayland|x11)[ \t]*$")

def desktop_ready(data):
    return _READY.search(data.replace(b"\r", b"")) is not None
