"""Capture a running QEMU live desktop after the serial readiness gate.

One frame is not enough to show a desktop, and the frame this used to publish
proved it: the readiness marker says plasmashell exists, not that anything is
painted, so the first screendump was a window on a black screen with no panel,
no wallpaper and no mascot behind it. A picture like that is not evidence of a
desktop and cannot be shown to anyone as one.

So two frames are taken:

* `desktop-early.ppm` is the frame at the readiness marker. It is kept for
  diagnosis - it is what the guest looked like the moment the shell answered -
  and it is never the picture that gets published.
* `desktop-ready.ppm` is taken once the desktop itself is drawn: the screen
  edges carry the wallpaper and the panel instead of black, the frame has the
  colour of a real desktop rather than a monochrome window, and two dumps in a
  row are identical, so nothing is still animating.

The frame is judged by what is in it, not by how long the guest has been up:
waiting a fixed time is what a slow machine punishes and a fast one wastes.
"""
import hashlib
import json
import socket
import sys
import time
from pathlib import Path
from windows_boot_capture import validate_ppm

# A desktop that is drawn reaches every edge of the screen: the wallpaper fills
# the frame and the panel sits on the bottom of it. A window alone leaves the
# margins black, which is exactly the picture this check exists to refuse.
EDGE_LIT_MINIMUM = 0.90
EDGE_LIT_LEVEL = 12
# A painted desktop carries a wallpaper gradient and a panel; a window on black
# carries the window's own few tones.
DESKTOP_COLOURS_MINIMUM = 64
DESKTOP_VISIBLE_MINIMUM = 0.25
# One lit pixel per this many is enough to tell "drawn" from "black".
SAMPLE_STEP = 40
# The desktop a real machine paints took longer than a minute to appear in the
# first build that measured it: the window was there and the wallpaper and panel
# were not. Four minutes of attempts, ten seconds apart, gives a slow guest the
# time a fast one does not need, and still ends well before a screen blanks.
ATTEMPTS = 24
INTERVAL_SECONDS = 10.0


def _lit(pixel):
    return max(pixel) >= 32


def _edge_positions(width, height):
    """The outer two-pixel frame plus the bottom strip the panel occupies."""
    strip = max(1, height // 20)
    seen = set()
    for x in range(width):
        for y in list(range(0, 2)) + list(range(height - strip, height)):
            seen.add((x, y))
    for y in range(height):
        for x in list(range(0, 2)) + list(range(width - 2, width)):
            seen.add((x, y))
    return seen


def screenshot_report(path):
    """What is in this frame: its size, its colour, and how much of it is lit."""
    data = Path(path).read_bytes()
    width, height = validate_ppm(data)
    if width < 640 or height < 480:
        raise ValueError("Desktop screenshot too small")
    pixels = data.split(b"\n", 3)[3]
    colours = set()
    for i in range(0, len(pixels), 3):
        colours.add(pixels[i:i + 3])
        if len(colours) >= DESKTOP_COLOURS_MINIMUM:
            break
    if len(colours) < 16:
        raise ValueError("Desktop screenshot lacks color diversity")
    # A cursor on a black screen can satisfy the color-count check alone.
    # Sample the frame on a regular spatial grid; require visible content in >= 10%.
    stride = max(1, (width * height) // 40000)
    samples = range(0, len(pixels), stride * 3)
    visible = sum(1 for i in samples if _lit(pixels[i:i + 3]))
    fraction = visible / len(samples)
    if fraction < 0.10:
        raise ValueError("Desktop screenshot is predominantly black")
    edge = _edge_positions(width, height)
    lit_edge = 0
    for x, y in edge:
        offset = (y * width + x) * 3
        if max(pixels[offset:offset + 3]) >= EDGE_LIT_LEVEL:
            lit_edge += 1
    return {"width": width, "height": height,
            "visible_fraction": round(fraction, 4),
            "colour_count": len(colours),
            "edge_lit_fraction": round(lit_edge / len(edge), 4),
            "sha256": hashlib.sha256(data).hexdigest()}


def judge(report):
    """Why this frame is not a desktop yet, as a list of reasons. Empty means it is."""
    reasons = []
    if report.get("edge_lit_fraction", 0) < EDGE_LIT_MINIMUM:
        reasons.append("the desktop edges are black: no wallpaper or panel behind the windows")
    if report.get("colour_count", 0) < DESKTOP_COLOURS_MINIMUM:
        reasons.append("the frame has %s colours, too few for a painted desktop"
                       % report.get("colour_count"))
    if report.get("visible_fraction", 0) < DESKTOP_VISIBLE_MINIMUM:
        reasons.append("only %s of the frame is lit" % report.get("visible_fraction"))
    return reasons


def _read_frame(path):
    """A frame's report, or the reason it could not be read at all."""
    try:
        return screenshot_report(path), None
    except ValueError as exc:
        return None, str(exc)


def record_early_frame(out, dump):
    """Take the frame at the readiness marker and write its report beside it.

    The report is written here, not at the end: a capture that fails never reaches
    the end, and the frame at the marker is the one that explains the failure. It
    used to be written nowhere, so a failed build printed "early frame: not
    readable" about a file it was supposed to have.
    """
    out = Path(out).resolve()
    image = out / "desktop-early.ppm"
    report_path = out / "desktop-early.json"
    dump(image)
    report, error = _read_frame(image)
    payload = dict(report) if report else {"error": error}
    payload["file"] = image.name
    report_path.write_text(json.dumps(payload, indent=2) + "\n")
    return report, error


def capture(sock, out, require_desktop=True, attempts=ATTEMPTS, interval=INTERVAL_SECONDS,
            wait=None):
    """The early frame, then the frame that shows a desktop, then the report of both."""
    wait = time.sleep if wait is None else wait
    out = Path(out).resolve()
    early = out / "desktop-early.ppm"
    ready = out / "desktop-ready.ppm"
    report_path = out / "desktop-ready.json"
    scratch = out / "desktop-settle.ppm"
    for path in (early, out / "desktop-early.json", ready, report_path):
        if path.exists():
            raise ValueError("Refusing stale screenshot output")
    attempts_log = []
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(30)
        connection.connect(sock)
        with connection.makefile("rwb") as stream:
            greeting = json.loads(stream.readline())
            if "QMP" not in greeting:
                raise ValueError("Invalid QMP greeting")

            def command(name, **kwargs):
                stream.write((json.dumps({"execute": name, "arguments": kwargs}) + "\n").encode())
                stream.flush()
                for _ in range(1000):
                    message = json.loads(stream.readline())
                    if "error" in message:
                        raise RuntimeError(message["error"])
                    if "return" in message:
                        return message["return"]
                raise RuntimeError("QMP reply missing")

            command("qmp_capabilities")
            status = command("query-status")
            if not status.get("running"):
                raise ValueError("Guest not running")
            early_report, early_error = record_early_frame(
                out, lambda image: command("screendump", filename=str(image)))
            if early_error:
                print(f"Early frame not usable, kept for diagnosis: {early_error}", flush=True)

            chosen = None
            chosen_frame = None
            previous = None
            for attempt in range(attempts):
                command("screendump", filename=str(scratch))
                report, error = _read_frame(scratch)
                if error:
                    attempts_log.append({"attempt": attempt + 1, "error": error})
                    print(f"Desktop capture attempt {attempt + 1}: {error}", flush=True)
                    previous = None
                    wait(interval)
                    continue
                stable = previous is not None and report["sha256"] == previous
                reasons = judge(report)
                attempts_log.append({"attempt": attempt + 1, "stable": stable,
                                     "visible_fraction": report["visible_fraction"],
                                     "colour_count": report["colour_count"],
                                     "edge_lit_fraction": report["edge_lit_fraction"],
                                     "reasons": reasons})
                if not require_desktop:
                    # The synthetic QA guest is not a desktop: it proves the QMP
                    # plumbing and the frame reader, and says so.
                    chosen, chosen_frame = report, scratch
                    break
                if not reasons and stable:
                    chosen, chosen_frame = report, scratch
                    break
                if reasons:
                    print(f"Desktop capture attempt {attempt + 1}: {reasons[0]}", flush=True)
                previous = report["sha256"]
                wait(interval)
            if chosen is None:
                reasons = attempts_log[-1].get("reasons") if attempts_log else None
                raise ValueError(
                    "No frame showed a painted desktop in %d attempts%s"
                    % (attempts, ": " + "; ".join(reasons) if reasons else ""))
            chosen_frame.replace(ready)
            status = command("query-status")
            if not status.get("running"):
                raise ValueError("Guest stopped during capture")
            result = dict(chosen)
            result["status"] = status
            result["early"] = early_report
            result["attempts"] = attempts_log
            result["require_desktop"] = require_desktop
            report_path.write_text(json.dumps(result, indent=2) + "\n")
            print("PASS: live desktop screenshot captured; visual review still required")


if __name__ == "__main__":
    capture(sys.argv[1], sys.argv[2])
