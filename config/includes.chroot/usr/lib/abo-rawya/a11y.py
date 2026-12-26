"""Give controls a name a screen reader can announce.

Most of the windows label a field with the row of a QFormLayout or with a plain
QLabel beside it. The field itself then has no accessible name, so a screen
reader announces an unlabelled combo box. This copies the visible label onto
the control.
"""
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QLabel, QLineEdit,
                             QPushButton, QSpinBox, QWidget)

CONTROLS = (QPushButton, QComboBox, QLineEdit, QSpinBox, QCheckBox)


def _named(widget):
    return bool((widget.accessibleName() or "").strip()
                or (getattr(widget, "text", lambda: "")() or "").strip()
                or (getattr(widget, "placeholderText", lambda: "")() or "").strip())


def label_controls(window):
    """Copy visible labels onto their controls. Returns how many were named."""
    named = 0
    for form in window.findChildren(QFormLayout):
        for row in range(form.rowCount()):
            item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
            field_item = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
            if item is None or field_item is None:
                continue
            label = item.widget()
            if not isinstance(label, QLabel):
                continue
            text = label.text().strip().rstrip(":").strip()
            if not text:
                continue
            field = field_item.widget()
            targets = [field] if field is not None else []
            if field is None and field_item.layout() is not None:
                for index in range(field_item.layout().count()):
                    widget = field_item.layout().itemAt(index).widget()
                    if widget is not None:
                        targets.append(widget)
            for target in targets:
                if isinstance(target, CONTROLS) and not (target.accessibleName() or "").strip():
                    target.setAccessibleName(text)
                    named += 1
    for widget in window.findChildren(QWidget):
        if not isinstance(widget, CONTROLS) or (widget.accessibleName() or "").strip():
            continue
        if widget.objectName() in ("qt_spinbox_lineedit", "qt_spinbox_buttons"):
            continue
        if _named(widget):
            continue
        parent = widget.parentWidget()
        if parent is None:
            continue
        # A QLabel immediately before the control in the same layout names it.
        layout = parent.layout()
        if layout is None:
            continue
        for index in range(layout.count()):
            if layout.itemAt(index).widget() is not widget or index == 0:
                continue
            previous = layout.itemAt(index - 1).widget()
            if isinstance(previous, QLabel) and previous.text().strip():
                widget.setAccessibleName(previous.text().strip().rstrip(":").strip())
                named += 1
            break
    return named
