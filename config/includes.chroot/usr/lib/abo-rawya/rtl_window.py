"""The mirroring rules, applied to a real widget instead of described.

`rtl_mirror` says what turns around in an Arabic window: a table's column order,
a dialog's button order, the side the scrollbar sits on. `rtl_apply` sets the
direction on a widget and its children. This module does the part in between — it
takes a real table or a real row of buttons and moves them.

Rules:

* A column's content moves with its header. Reversing the headers alone would put
  every value under the wrong name.
* A column that holds numbers, paths, versions or digests keeps its left-to-right
  alignment even inside an Arabic table, using the same test `rtl_apply` uses.
* Mirroring twice brings the widget back to where it started, so a language switch
  cannot leave a table half-turned.
* Nothing here reads a file, starts a process or decides text. It moves what is
  already on screen.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QTableWidget

import rtl_apply
import rtl_mirror

BAD_WIDGET = "العكس محتاج جدول أو صف أزرار."
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


def snapshot(table):
    """What the table holds now, so it can be put back in another order."""
    if not isinstance(table, QTableWidget):
        raise ValueError(BAD_WIDGET)
    columns = table.columnCount()
    headers = [table.horizontalHeaderItem(index).text() if table.horizontalHeaderItem(index) else ""
               for index in range(columns)]
    rows = []
    for row in range(table.rowCount()):
        cells = []
        for column in range(columns):
            item = table.item(row, column)
            cells.append("" if item is None else item.text())
        rows.append(cells)
    return {"headers": headers, "rows": rows}


def alignments(data):
    """Which columns stay left to right, decided by what is in them."""
    found = []
    for column, _ in enumerate(data["headers"]):
        sample = ""
        for row in data["rows"]:
            if row[column].strip():
                sample = row[column]
                break
        found.append(LEFT if rtl_apply.keeps_left_to_right(sample) else RIGHT)
    return found


def fill(table, data):
    """Write headers and rows back, in the order they are given."""
    table.setColumnCount(len(data["headers"]))
    table.setRowCount(len(data["rows"]))
    table.setHorizontalHeaderLabels(list(data["headers"]))
    for row, cells in enumerate(data["rows"]):
        for column, value in enumerate(cells):
            item = table.item(row, column)
            if item is None:
                from PyQt6.QtWidgets import QTableWidgetItem
                item = QTableWidgetItem()
                table.setItem(row, column, item)
            item.setText(value)


def mirror_table(table):
    """Turn the columns around, contents with headers, and keep numbers left."""
    data = snapshot(table)
    columns = len(data["headers"])
    order = list(range(columns - 1, -1, -1))
    turned = {"headers": [data["headers"][index] for index in order],
              "rows": [[row[index] for index in order] for row in data["rows"]]}
    kept = [alignments(data)[index] for index in order]
    fill(table, turned)
    for column, alignment in enumerate(kept):
        for row in range(table.rowCount()):
            item = table.item(row, column)
            if item is not None:
                item.setTextAlignment(alignment)
    return {"columns": columns, "order": order,
            "left_to_right": [index for index, alignment in enumerate(kept) if alignment == LEFT]}


def mirror_buttons(container):
    """Put a row of buttons in reading order, without dropping any of them."""
    buttons = container.findChildren(QPushButton)
    layout = container.layout()
    if not buttons or not isinstance(layout, QHBoxLayout):
        raise ValueError(BAD_WIDGET)
    for button in buttons:
        layout.removeWidget(button)
    turned = list(reversed(buttons))
    for button in turned:
        layout.addWidget(button)
    return {"buttons": [button.text() for button in turned]}


def apply(widget, kind, language="ar", mirrored=True):
    """The whole thing for one surface: direction, then the moves its kind earns."""
    if kind not in rtl_mirror.KINDS:
        raise ValueError(rtl_mirror.BAD_KIND)
    if not isinstance(mirrored, bool):
        raise ValueError(rtl_mirror.BAD_LAYOUT)
    direction = rtl_apply.apply_direction(widget, language)
    moved = None
    if mirrored and kind == rtl_mirror.TABLE:
        moved = mirror_table(widget)
    elif mirrored and kind == rtl_mirror.DIALOG:
        try:
            moved = mirror_buttons(widget)
        except ValueError:
            moved = None
    return {"kind": kind, "direction": direction["direction"], "widgets": direction["widgets"],
            "moved": moved, "line": rtl_mirror.describe_rules(kind, rtl_mirror.rules(kind)["mirror"])}
