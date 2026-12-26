"""Measure how long desktop navigation actually takes.

Run it on the machine you want to judge: `python3 tests/navigation_profile.py`.
It prints one line per action and writes navigation-profile.json next to itself.

Two kinds of number are reported, because they fail differently:
  cold   one action in a fresh process, the way the hub launches every window
  warm   the same action repeated in one process, which isolates the code from
         process startup
No improvement may be claimed without re-running this and comparing.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "config/includes.chroot/usr/lib/abo-rawya"
ENV = dict(os.environ, QT_QPA_PLATFORM=os.environ.get("QT_QPA_PLATFORM", "offscreen"))
WINDOWS = ["hub", "settings", "theme_editor", "trash_window", "storage_preflight_ui",
           "runtime_window", "mascot_studio", "android_manager", "behavior_studio",
           "developer_studio", "reader_window", "playground"]
REPEAT = 5


def cold():
    rows = []
    for name in WINDOWS:
        started = time.perf_counter()
        run = subprocess.run([sys.executable, "-c", f"import {name}"], cwd=str(LIB), env=ENV,
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        took = (time.perf_counter() - started) * 1000
        rows.append({"action": f"cold import {name}", "ms": round(took, 1),
                     "ok": run.returncode == 0})
    return rows


def warm():
    sys.path.insert(0, str(LIB))
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    import hub, settings, theme_editor, trash_window, runtime_window, mascot_studio
    import preferences, theme_store
    builders = {
        "hub": lambda: hub.Hub(),
        "settings": lambda: settings.Settings(),
        "theme_editor": lambda: theme_editor.ThemeEditor(),
        "trash_window": lambda: trash_window.TrashWindow(),
        "runtime_window": lambda: runtime_window.RuntimeWindow(),
        "mascot_studio": lambda: mascot_studio.MascotStudio(),
    }
    rows = []
    for name, build in builders.items():
        samples = []
        for _ in range(REPEAT):
            started = time.perf_counter()
            window = build()
            window.show()
            app.processEvents()
            samples.append((time.perf_counter() - started) * 1000)
            window.close()
            app.processEvents()
        rows.append({"action": f"open {name}", "ms": round(sorted(samples)[len(samples) // 2], 1),
                     "ok": True})
    for label, call in (("preferences.load", preferences.load),
                        ("theme_store.all_themes", theme_store.all_themes)):
        started = time.perf_counter()
        for _ in range(50):
            call()
        rows.append({"action": label, "ms": round((time.perf_counter() - started) / 50 * 1000, 2), "ok": True})
    return rows


def paint():
    """Construction, first show and first paint per window, plus widget count."""
    sys.path.insert(0, str(LIB))
    from PyQt6.QtWidgets import QApplication, QWidget
    app = QApplication(sys.argv)
    import hub, settings, theme_editor, trash_window, runtime_window, mascot_studio
    cases = {"hub": hub.Hub, "settings": settings.Settings, "theme_editor": theme_editor.ThemeEditor,
             "trash_window": trash_window.TrashWindow, "runtime_window": runtime_window.RuntimeWindow,
             "mascot_studio": mascot_studio.MascotStudio}
    rows = []
    for name, build in cases.items():
        started = time.perf_counter()
        window = build()
        built = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        window.show()
        app.processEvents()
        shown = (time.perf_counter() - started) * 1000
        started = time.perf_counter()
        window.grab()
        app.processEvents()
        painted = (time.perf_counter() - started) * 1000
        widgets = len(window.findChildren(QWidget))
        window.close()
        for label, value in (("construct", built), ("show", shown), ("paint", painted)):
            rows.append({"action": f"{label} {name}", "ms": round(value, 1), "ok": True,
                         "widgets": widgets})
    return rows


def main():
    rows = cold() + warm() + paint()
    for row in rows:
        print(f"{row['ms']:9.1f} ms  {row['action']}{'' if row['ok'] else '  FAILED'}")
    Path(__file__).with_name("navigation-profile.json").write_text(
        json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    return 0 if all(row["ok"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
