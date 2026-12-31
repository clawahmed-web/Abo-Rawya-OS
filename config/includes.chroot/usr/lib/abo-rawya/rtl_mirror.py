"""What mirrors in an Arabic window, and what must never mirror.

`rtl_apply` sets the direction and keeps paths, links and versions in their own
order. What is left is the shape of the thing: a table's columns, a dialog's
buttons, the side a scrollbar sits on, and which icons are arrows that should
turn around and which are pictures that should not.

Four rules hold:

* Only what carries direction mirrors. A chevron points the way the eye travels,
  so it turns; a play triangle is a picture of a play button, so it does not.
* Numbers, paths, digests and clocks never mirror, whatever the window does.
* A table mirrors its column order, and the first column — the one the owner
  reads first — ends up on the right.
* Nothing here changes a widget. It answers with the list of what to do, and the
  caller does it.
"""
TABLE = "table"
DIALOG = "dialog"
LIST = "list"
WINDOW = "window"
KINDS = (TABLE, DIALOG, LIST, WINDOW)

MIRROR = "mirror"
KEEP = "keep"

DIRECTIONAL_ICONS = ("chevron", "arrow", "back", "forward", "next", "previous", "progress")
FIXED_ICONS = ("play", "pause", "stop", "logo", "clock", "check", "close", "search", "media")

BAD_KIND = "النوع ده مش من أنواع الواجهة المعروفة."
BAD_ICON = "الأيقونة لازم تكون معروفة أو directional=false."
BAD_LAYOUT = "الطلب محتاج نوع واتجاه."

RULES = {
    TABLE: {"mirror": ["column_order", "scrollbar_side", "header_alignment"],
            "keep": ["numeric_cells", "digest_cells", "path_cells"]},
    DIALOG: {"mirror": ["button_order", "label_alignment"],
             "keep": ["keyboard_shortcuts", "numbers"]},
    LIST: {"mirror": ["scrollbar_side", "indent_side", "expand_chevron"],
           "keep": ["numbers", "paths"]},
    WINDOW: {"mirror": ["title_alignment", "scrollbar_side", "toolbar_order"],
             "keep": ["window_controls_side", "clocks"]},
}


def rules(kind):
    """What mirrors and what stays, for one kind of surface."""
    if kind not in KINDS:
        raise ValueError(BAD_KIND)
    chosen = RULES[kind]
    return {"kind": kind, "mirror": list(chosen["mirror"]), "keep": list(chosen["keep"]),
            "line": describe_rules(kind, chosen["mirror"])}


def mirrors_icon(name):
    """Whether this icon turns around in an Arabic window."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError(BAD_ICON)
    lowered = name.strip().lower()
    if lowered in DIRECTIONAL_ICONS:
        return True
    if lowered in FIXED_ICONS:
        return False
    raise ValueError(BAD_ICON)


def layout(kind, mirrored=True):
    """The steps in the order they are applied, each with its reason."""
    if kind not in KINDS:
        raise ValueError(BAD_KIND)
    if not isinstance(mirrored, bool):
        raise ValueError(BAD_LAYOUT)
    chosen = RULES[kind]
    if not mirrored:
        return {"kind": kind, "mirrored": False, "steps": [],
                "line": "الواجهة لاتينية، فمفيش حاجة بتتعكس."}
    steps = []
    for item in chosen["mirror"]:
        steps.append({"step": item, "reason": "بياخد اتجاه القراءة، فبيتعكس."})
    for item in chosen["keep"]:
        steps.append({"step": item, "keep": True,
                      "reason": "مش بياخد اتجاه، فبيفضل زي ما هو."})
    return {"kind": kind, "mirrored": True, "steps": steps,
            "line": describe_rules(kind, chosen["mirror"])}


def describe_rules(kind, mirrored_items):
    """One Arabic line for the panel."""
    if kind not in KINDS:
        raise ValueError(BAD_KIND)
    return "{}: {} حاجة بتتعكس، والباقي بيفضل زي ما هو.".format(kind, len(mirrored_items))
