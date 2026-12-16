"""Capture a running QEMU live desktop after the serial readiness gate."""
import hashlib
import json
import socket
import sys
from pathlib import Path
from windows_boot_capture import validate_ppm


def screenshot_report(path):
    data=Path(path).read_bytes()
    width,height=validate_ppm(data)
    if width<640 or height<480:
        raise ValueError("Desktop screenshot too small")
    pixels=data.split(b"\n",3)[3]
    colors=set()
    for i in range(0,len(pixels),3):
        colors.add(pixels[i:i+3])
        if len(colors)>=16:break
    if len(colors)<16:raise ValueError("Desktop screenshot lacks color diversity")
    return {"width":width,"height":height,"sha256":hashlib.sha256(data).hexdigest()}


def capture(sock,out):
    out=Path(out).resolve()
    image=out/"desktop-ready.ppm"
    report=out/"desktop-ready.json"
    if image.exists() or report.exists():raise ValueError("Refusing stale screenshot output")
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(30);connection.connect(sock)
        with connection.makefile("rwb") as stream:
            greeting=json.loads(stream.readline())
            if "QMP" not in greeting:raise ValueError("Invalid QMP greeting")
            def command(name,**kwargs):
                stream.write((json.dumps({"execute":name,"arguments":kwargs})+"\n").encode())
                stream.flush()
                for _ in range(1000):
                    message=json.loads(stream.readline())
                    if "error" in message:raise RuntimeError(message["error"])
                    if "return" in message:return message["return"]
                raise RuntimeError("QMP reply missing")
            command("qmp_capabilities")
            status=command("query-status")
            if not status.get("running"):raise ValueError("Guest not running")
            command("screendump",filename=str(image))
            result=screenshot_report(image)
            result["status"]=status
            report.write_text(json.dumps(result,indent=2)+"\n")
            print("PASS: live desktop screenshot captured; visual review still required")


if __name__=="__main__":
    capture(sys.argv[1],sys.argv[2])
