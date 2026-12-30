"""What the error window shows, decided before any window exists.

`error_guide` knows the answer. A window needs a title, a few short blocks, the
buttons that belong with them and a size that fits — and the same answer has to be
able to become a window, a notification, or one paragraph the owner copies to send
to somebody. So the layout is decided here as plain data, and the window that draws
it stays thin.

Four rules hold:

* Nothing is invented. Every block comes from the guide, and a report the guide does
  not know shows the honest line at the top rather than a made-up cause.
* Buttons are actions the app can actually take: copy the explanation, open the
  folder when the answer names one, and close. No button promises a repair.
* The size follows the text, inside a floor and a ceiling, so a long answer is not
  cut and a short one does not open a huge empty window.
* The paragraph the owner copies is the guide's own text, word for word.
"""
import error_guide

PANEL_WIDTH = 560
MIN_HEIGHT = 320
MAX_HEIGHT = 720
LINE_HEIGHT = 22
BASE_HEIGHT = 220

COPY = "copy"
OPEN_FOLDER = "open_folder"
CLOSE = "close"

COPY_LABEL = "انسخ الشرح"
OPEN_LABEL = "افتح المكان"
CLOSE_LABEL = "قفل"

NOT_A_REPORT = "اللوحة محتاجة تفاصيل الخطأ."


def _report(value):
    if not isinstance(value, dict):
        raise ValueError(NOT_A_REPORT)
    return value


def _folder(path):
    if not path:
        return ""
    cut = path.replace("\\", "/").rstrip("/").rsplit("/", 1)
    return cut[0] if len(cut) == 2 else ""


def _height(answer, steps):
    lines = 3 + len(steps) + (1 if answer.get("source") else 0)
    for step in steps:
        lines += max(1, len(step) // 60)
    height = BASE_HEIGHT + lines * LINE_HEIGHT
    return max(MIN_HEIGHT, min(MAX_HEIGHT, height))


def buttons(answer, path):
    """The buttons this answer earns, in the order the window shows them."""
    found = [{"id": COPY, "label": COPY_LABEL}]
    if _folder(path):
        found.append({"id": OPEN_FOLDER, "label": OPEN_LABEL, "path": _folder(path)})
    found.append({"id": CLOSE, "label": CLOSE_LABEL})
    return found


def panel(report):
    """The window as data: a title, the blocks, the buttons and the size."""
    answer = error_guide.explain(_report(report))
    steps = list(answer["steps"])
    blocks = [{"heading": "السبب", "body": answer["cause"]}]
    if steps:
        blocks.append({"heading": "الحل", "body": " ".join(
            "{}) {}".format(number + 1, step) for number, step in enumerate(steps))})
    if answer.get("source"):
        blocks.append({"heading": "المصدر الرسمي", "body": answer["source"]})
    numbered = [{"number": number + 1, "text": step}
                for number, step in enumerate(steps)]
    return {
        "id": answer["id"],
        "unknown": not answer["known"],
        "title": "خطأ: {}".format(answer["title"]),
        "headline": answer["what"],
        "blocks": blocks,
        "steps": numbered,
        "buttons": buttons(answer, report.get("path", "")),
        "copy_text": answer["text"],
        "width": PANEL_WIDTH,
        "height": _height(answer, steps),
    }


def summary(panel_data):
    """One line for a notification, from the same data the window uses."""
    if not isinstance(panel_data, dict) or "headline" not in panel_data:
        raise ValueError(NOT_A_REPORT)
    head = panel_data["headline"]
    first = ""
    if panel_data.get("steps"):
        first = " — الخطوة الأولى: {}".format(panel_data["steps"][0]["text"])
    return "{}{}".format(head, first)
