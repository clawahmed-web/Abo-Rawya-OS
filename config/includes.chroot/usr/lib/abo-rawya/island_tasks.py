"""Tasks the island watches.

A task is anything with a label, a progress and an end: a download, a copy, a
build. Producers write a task into a small JSON store and update it; the island
reads the store and draws it. That keeps the island independent of whatever is
doing the work, and it means a task survives an island restart.

Writes are atomic, so a reader never sees half a file, and a transfer writes to
`.part` and renames on success, so a failed download never replaces a good file.
"""
import json
import os
import re
import tempfile
import threading
import time
import urllib.request
import uuid
from pathlib import Path

RUNNING = "running"
DONE = "done"
FAILED = "failed"

_CHUNK = 262144
# Each progress write rewrites the store, so a 4 GB download must not write
# thousands of times: one update per percent or per half second is plenty.
_REPORT_STEP = 0.01
_REPORT_SECONDS = 0.5
_LOCK = threading.Lock()
_SAFE = re.compile(r"[^A-Za-z0-9._\- \u0600-\u06FF]+")


def state_dir():
    root = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local/state")
    return Path(root) / "abo-rawya"


def store_path():
    return state_dir() / "island-tasks.json"


def downloads_dir():
    return Path(os.environ.get("XDG_DOWNLOAD_DIR") or (Path.home() / "Downloads"))


def _read(path):
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    return [task for task in raw if isinstance(task, dict) and task.get("id")]


def load(path=None):
    return _read(path or store_path())


def _write(tasks, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".tasks-", dir=str(path.parent))
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(tasks, stream, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def _mutate(path, change):
    with _LOCK:
        tasks = _read(path)
        tasks = change(tasks)
        _write(tasks, path)
        return tasks


def add(label, total=None, kind="transfer", path=None):
    """Register a task and return its id."""
    path = path or store_path()
    task = {
        # Two tasks can start in the same millisecond; the id still has to be unique.
        "id": uuid.uuid4().hex,
        "label": str(label),
        "kind": kind,
        "state": RUNNING,
        "progress": None,
        "total": total,
        "detail": "",
        "started": time.time(),
        "updated": time.time(),
    }
    _mutate(path, lambda tasks: tasks + [task])
    return task["id"]


def update(task_id, path=None, **fields):
    path = path or store_path()

    def change(tasks):
        for task in tasks:
            if task.get("id") == task_id:
                task.update({key: value for key, value in fields.items() if key != "id"})
                task["updated"] = time.time()
        return tasks

    _mutate(path, change)


def finish(task_id, state=DONE, detail="", path=None):
    update(task_id, path=path, state=state, detail=detail, progress=1.0 if state == DONE else None)


def remove(task_id, path=None):
    path = path or store_path()
    _mutate(path, lambda tasks: [task for task in tasks if task.get("id") != task_id])


def prune(max_age=3600, path=None):
    """Drop finished tasks nobody acknowledged, and anything abandoned."""
    path = path or store_path()
    now = time.time()

    def change(tasks):
        return [task for task in tasks
                if task.get("state") == RUNNING or now - float(task.get("updated", 0)) < max_age]

    return _mutate(path, change)


def safe_name(text):
    name = _SAFE.sub("_", str(text)).strip(" ._")
    return name or "download"


def unique_path(directory, name):
    directory = Path(directory)
    target = directory / name
    if not target.exists():
        return target
    stem, suffix = Path(name).stem, Path(name).suffix
    index = 2
    while True:
        candidate = directory / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
        index += 1


def transfer(url, destination=None, task_id=None, opener=None, path=None):
    """Download a URL, or copy a local file, reporting progress to the store.

    Returns the finished path. The bytes land in a `.part` file and are renamed
    only once complete, so a failed transfer never replaces a good file.
    """
    opener = opener or urllib.request.urlopen
    target_dir = Path(destination) if destination else downloads_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    source = str(url)
    name = safe_name(Path(source.split("?")[0].rstrip("/")).name)
    target = unique_path(target_dir, name)
    partial = target.with_name(target.name + ".part")
    task_id = task_id or add(name, path=path)
    try:
        if source.startswith(("http://", "https://", "ftp://")):
            with opener(source) as response:
                total = response.headers.get("Content-Length")
                total = int(total) if total and total.isdigit() else None
                update(task_id, path=path, total=total, progress=0.0 if total else None)
                done = 0
                last_report, reported = time.monotonic(), -1.0
                with partial.open("wb") as out:
                    while True:
                        chunk = response.read(_CHUNK)
                        if not chunk:
                            break
                        out.write(chunk)
                        done += len(chunk)
                        if total:
                            fraction = done / total
                            if fraction - reported >= _REPORT_STEP or time.monotonic() - last_report >= _REPORT_SECONDS:
                                update(task_id, path=path, progress=fraction)
                                reported, last_report = fraction, time.monotonic()
        else:
            origin = Path(source[7:] if source.startswith("file://") else source)
            total = origin.stat().st_size
            update(task_id, path=path, total=total, progress=0.0)
            done = 0
            last_report, reported = time.monotonic(), -1.0
            with origin.open("rb") as source_stream, partial.open("wb") as out:
                while True:
                    chunk = source_stream.read(_CHUNK)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    fraction = done / total if total else 1.0
                    if fraction - reported >= _REPORT_STEP or time.monotonic() - last_report >= _REPORT_SECONDS:
                        update(task_id, path=path, progress=fraction)
                        reported, last_report = fraction, time.monotonic()
        os.replace(partial, target)
        finish(task_id, DONE, detail=str(target), path=path)
        return target
    except BaseException as error:
        try:
            partial.unlink()
        except OSError:
            pass
        finish(task_id, FAILED, detail=f"{type(error).__name__}: {error}", path=path)
        raise


def transfer_in_background(url, destination=None, path=None):
    """Start a transfer without blocking the caller; the island watches the store."""
    task_id = add(safe_name(Path(str(url).split("?")[0].rstrip("/")).name), path=path)

    def work():
        try:
            transfer(url, destination=destination, task_id=task_id, path=path)
        except Exception:
            pass

    thread = threading.Thread(target=work, name="island-transfer", daemon=True)
    thread.start()
    return task_id


def main(argv=None):
    """Let a shell script report a system task without importing anything."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Report a task to the island")
    parser.add_argument("command", choices=("add", "update", "done", "failed", "list"))
    parser.add_argument("task_id", nargs="?")
    parser.add_argument("--label", default="Task")
    parser.add_argument("--progress", type=float)
    parser.add_argument("--detail", default="")
    args = parser.parse_args(argv)

    if args.command == "add":
        print(add(args.label))
    elif args.command == "update":
        update(args.task_id, progress=args.progress, detail=args.detail)
    elif args.command == "done":
        finish(args.task_id, DONE, detail=args.detail)
    elif args.command == "failed":
        finish(args.task_id, FAILED, detail=args.detail)
    else:
        for task in load():
            print(f"{task['id']}\t{task['state']}\t{task.get('progress')}\t{task['label']}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
