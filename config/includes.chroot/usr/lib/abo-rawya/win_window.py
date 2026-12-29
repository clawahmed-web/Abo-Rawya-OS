"""A Windows program in its own window on the Linux desktop.

The guest keeps the program, the host keeps the frame. RemoteApp over FreeRDP is
the route that survives a laptop with one GPU: nothing is passed through, the
guest draws, the host only shows a window. No password is ever written down
here — the connection asks for it, or the guest has no password.
"""
import re

NOT_RUNNING = "الضيف لازم يبقى شغال الأول."
NO_ADDRESS = "عنوان الضيف ناقص."
BAD_ADDRESS = "عنوان الضيف مش صالح."
NO_USER = "اسم مستخدم ويندوز ناقص."
NO_APPS = "مفيش تطبيق واحد في القائمة."
NOT_A_LIST = "التطبيقات لازم تبقى قائمة."
NO_APP = "مسار التطبيق جوه ويندوز ناقص."
BAD_APP = "مسار التطبيق لازم يبدأ بحرف قرص، مثال C:\\Program Files\\App\\app.exe."
NO_LABEL = "التطبيق محتاج اسم يظهر في النافذة."
DUPLICATE = "نفس الاسم مستخدم في تطبيق تاني."
RDP_OFF = "الوصول عن بعد (RDP) مقفول جوه ويندوز — يتفتح يدوي مرة واحدة."
PASSWORD_REFUSED = "مفيش باسورد في الخطة: الاتصال هو اللي يسأل."
READY = "النوافذ جاهزة."

ADDRESS = re.compile(r"^[0-9A-Za-z]([0-9A-Za-z.-]*[0-9A-Za-z])?$")
DRIVE_PATH = re.compile(r"^[A-Za-z]:\\")
SECRET_KEYS = ("password", "passwd", "pass", "secret", "pin")


def _address(value):
    if not isinstance(value, str) or not value.strip():
        return None, NO_ADDRESS
    text = value.strip()
    if not ADDRESS.match(text) or ".." in text:
        return None, BAD_ADDRESS
    return text, None


def _has_secret(request):
    for key in request:
        if str(key).strip().lower() in SECRET_KEYS:
            return True
    return False


def window(request):
    """One application, or the reason it cannot get a window."""
    if not isinstance(request, dict):
        raise ValueError("a window is a mapping")
    path = request.get("path")
    if not isinstance(path, str) or not path.strip():
        return {"ok": False, "reason": NO_APP}
    path = path.strip()
    if not DRIVE_PATH.match(path):
        return {"ok": False, "reason": BAD_APP}
    label = request.get("label")
    label = label.strip() if isinstance(label, str) else ""
    if not label:
        label = re.split(r"[\\/]", path)[-1]
        label = re.sub(r"(?i)\.exe$", "", label).strip()
    if not label:
        return {"ok": False, "reason": NO_LABEL}
    extra = request.get("args") or []
    if not isinstance(extra, list) or not all(isinstance(item, str) for item in extra):
        raise ValueError("arguments are a list of strings")
    return {"ok": True, "reason": READY, "label": label, "path": path, "args": list(extra)}


def plan(request):
    """Every window the guest can give, refused as a whole if one cannot."""
    if not isinstance(request, dict):
        raise ValueError("a plan is a mapping")
    if _has_secret(request):
        return {"ok": False, "reason": PASSWORD_REFUSED, "windows": []}
    state = (request.get("vm_state") or "").strip().lower()
    if state != "running":
        return {"ok": False, "reason": NOT_RUNNING, "windows": []}
    address, problem = _address(request.get("address"))
    if problem:
        return {"ok": False, "reason": problem, "windows": []}
    user = request.get("user")
    user = user.strip() if isinstance(user, str) else ""
    if not user:
        return {"ok": False, "reason": NO_USER, "windows": []}
    if not request.get("rdp_enabled"):
        return {"ok": False, "reason": RDP_OFF, "windows": []}
    wanted = request.get("apps")
    if not isinstance(wanted, list):
        return {"ok": False, "reason": NOT_A_LIST, "windows": []}
    if not wanted:
        return {"ok": False, "reason": NO_APPS, "windows": []}

    host = {"address": address, "user": user}
    windows = []
    labels = {}
    for item in wanted:
        result = window(item)
        if not result["ok"]:
            return {"ok": False, "reason": result["reason"], "windows": []}
        if result["label"].lower() in labels:
            return {"ok": False, "reason": DUPLICATE, "windows": []}
        labels[result["label"].lower()] = result["path"]
        windows.append({
            "label": result["label"],
            "path": result["path"],
            "argv": arguments(host, result),
            "rdp": rdp_text(host, result),
        })
    return {"ok": True, "reason": READY, "host": host, "windows": windows}


def arguments(host, window):
    """The FreeRDP arguments for one window, in a stable order."""
    if not isinstance(host, dict) or not isinstance(window, dict):
        raise ValueError("a host and a window are mappings")
    argv = [
        "xfreerdp",
        "/v:" + host["address"],
        "/u:" + host["user"],
        "/cert:tofu",
        "/dynamic-resolution",
        "/clipboard",
        "/app:program:" + window["path"],
        "/app:name:" + window["label"],
    ]
    if window.get("args"):
        argv.append("/app:cmd:" + " ".join(window["args"]))
    return argv


def rdp_text(host, window):
    """The same window as a saved .rdp file, for the file manager."""
    if not isinstance(host, dict) or not isinstance(window, dict):
        raise ValueError("a host and a window are mappings")
    lines = [
        "full address:s:" + host["address"],
        "username:s:" + host["user"],
        "prompt for credentials:i:1",
        "authentication level:i:0",
        "remoteapplicationmode:i:1",
        "remoteapplicationprogram:s:" + window["path"],
        "remoteapplicationname:s:" + window["label"],
        "redirectclipboard:i:1",
        "dynamic resolution:i:1",
    ]
    if window.get("args"):
        lines.append("remoteapplicationcmdline:s:" + " ".join(window["args"]))
    return "\r\n".join(lines) + "\r\n"


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a plan has an outcome")
    if not result["ok"]:
        return "نوافذ ويندوز: مرفوضة — %s" % result["reason"]
    names = ", ".join(item["label"] for item in result["windows"])
    return "نوافذ ويندوز: %d نافذة (%s)." % (len(result["windows"]), names)
