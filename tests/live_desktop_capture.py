"""Capture a running QEMU live desktop after the serial readiness gate."""
import hashlib
import json
import socket
import sys
import time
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
    # A cursor on a black screen can satisfy the color-count check alone.
    # Sample the frame on a regular spatial grid; require visible content in >= 10%.
    stride=max(1,(width*height)//40000)
    samples=range(0,len(pixels),stride*3)
    visible=sum(1 for i in samples if max(pixels[i:i+3])>=32)
    fraction=visible/len(samples)
    if fraction<0.10:raise ValueError("Desktop screenshot is predominantly black")
    return {"width":width,"height":height,"visible_fraction":round(fraction,4),"sha256":hashlib.sha256(data).hexdigest()}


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
            for attempt in range(13):
                command("screendump",filename=str(image))
                try:
                    result=screenshot_report(image)
                    break
                except ValueError as exc:
                    print(f"Desktop capture attempt {attempt+1}: {exc}",flush=True)
                    if attempt==12:raise
                    time.sleep(10)
            status=command("query-status")
            if not status.get("running"):raise ValueError("Guest stopped during capture")
            result["status"]=status
            report.write_text(json.dumps(result,indent=2)+"\n")
            print("PASS: live desktop screenshot captured; visual review still required")


if __name__=="__main__":
    capture(sys.argv[1],sys.argv[2])
