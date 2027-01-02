"""Read-only storage inventory and raw-capacity estimate dialog."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QSpinBox,
)
from install_storage_preflight import (collect_storage_inventory, estimate_install_capacity, compare_storage_snapshots)
from activity_log import isolate as _isolate
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font,digits as _digits


def _t(text):
    return _bridge(text,_load_language())


def _n(text):
    return _digits(text,_load_language())


def _read_line(count):
    """Arabic counts a disk by range, not by a number beside a noun.

    "٣ قرص" is not Arabic for three disks; three to ten take «أقراص», eleven and up take
    the singular again, and one and two have their own words.
    """
    if count == 0:
        return _t("No disk was read.")
    if count == 1:
        return _t("One disk was read.")
    if count == 2:
        return _t("Two disks were read.")
    if 3 <= count <= 10:
        return _t("{} disks were read.").format(_n(count))
    return _t("{} disk(s) read.").format(_n(count))


def _capacity(size_bytes):
    """A capacity a person can compare: "512 GB", not a twelve-digit run of bytes.

    Arabic-Indic digits are fine for a count of disks and unreadable for a long number,
    where the zero looks like a separator, so the column shows the decimal capacity and
    the exact byte count lives in the tooltip and the preview line.
    """
    size = int(size_bytes)
    for unit, scale in (("TiB", 1024 ** 4), ("GiB", 1024 ** 3), ("MiB", 1024 ** 2)):
        if size >= scale:
            return "{:g} {}".format(round(size / scale, 1), unit)
    return "{} KiB".format(max(1, round(size / 1024)))


class StoragePreflightDialog(QDialog):
    """Display advisory raw-capacity comparisons; never selects or modifies a disk."""

    def __init__(self, parent=None, *, reader=collect_storage_inventory):
        super().__init__(parent)
        self.reader = reader
        self.previous_inventory = None
        self.setWindowTitle(_t("Storage preflight — read-only"))
        self.resize(900, 480)
        outer = QVBoxLayout(self)
        self.notice = QLabel(_t(
            "Read-only inventory. Estimates use raw device capacity only, not free space. "
            "No disk is selected, mounted, partitioned, formatted, or modified."
        ))
        self.notice.setWordWrap(True)
        outer.addWidget(self.notice)

        thresholds = QHBoxLayout()
        thresholds.addWidget(QLabel(_t("Required capacity (GiB):")))
        self.required_gib = QSpinBox()
        self.required_gib.setRange(1, 1000000)
        self.required_gib.setValue(40)
        thresholds.addWidget(self.required_gib)
        thresholds.addWidget(QLabel(_t("Safety reserve (GiB):")))
        self.reserve_gib = QSpinBox()
        self.reserve_gib.setRange(0, 1000000)
        self.reserve_gib.setValue(10)
        thresholds.addWidget(self.reserve_gib)
        outer.addLayout(thresholds)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            _t("Device"), _t("Raw capacity"), _t("Model / transport"),
            _t("Mountpoints"), _t("Protection"), _t("Capacity estimate"),
        ])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        # The theme paints a table cell from the widget background only; it has no
        # alternate-row colour, so alternating rows came out as white blocks with
        # light text. The rows are already separated by the grid, so keep one colour.
        self.table.setAlternatingRowColors(False)
        self.table.currentCellChanged.connect(self.preview_candidate)
        outer.addWidget(self.table)

        self.candidate_preview = QLabel(_t(
            "Candidate preview only. No installation target is selected or saved."
        ))
        self.candidate_preview.setWordWrap(True)
        outer.addWidget(self.candidate_preview)

        self.status = QLabel(_t("Inventory has not been read yet."))
        self.status.setWordWrap(True)
        outer.addWidget(self.status)
        actions = QHBoxLayout()
        self.refresh_button = QPushButton(_t("Rescan devices"))
        self.close_button = QPushButton(_t("Close"))
        actions.addWidget(self.refresh_button)
        actions.addStretch()
        actions.addWidget(self.close_button)
        outer.addLayout(actions)
        outer.addStretch(1)
        self.refresh_button.clicked.connect(self.refresh)
        self.required_gib.valueChanged.connect(self.refresh)
        self.reserve_gib.valueChanged.connect(self.refresh)
        self.close_button.clicked.connect(self.reject)
        self.refresh()
        _apply_font(self,_load_language());_apply_direction(self,_load_language())
        self.setMinimumWidth(900);self.adjustSize()
        self.table.horizontalHeader().setSectionResizeMode(self.table.horizontalHeader().ResizeMode.ResizeToContents)

    def _fit_height(self):
        """Make the table exactly as tall as its rows.

        A row half under the buttons reads as a list that continues, so the height is
        measured from the widget itself once it is laid out (see showEvent), not
        guessed from the font.
        """
        self.table.resizeRowsToContents()
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        rows = sum(self.table.rowHeight(row) for row in range(self.table.rowCount()))
        chrome = self.table.height() - self.table.viewport().height()
        if chrome <= 0:
            chrome = self.table.horizontalHeader().height() + 2 * self.table.frameWidth() + 4
        self.table.setFixedHeight(chrome + rows + 2)

    def showEvent(self, event):
        super().showEvent(event)
        self._fit_height()

    def _fit_columns(self):
        """Widen the dialog until every column shows its text, and keep it in reach.

        A cut cell is a lie about the disk: the capacity estimate is the last thing a
        person reads before deciding. So the dialog grows to fit its columns up to the
        screen, and every cell carries its full text as a tooltip for the small screen.
        """
        for row in range(self.table.rowCount()):
            for column in range(self.table.columnCount()):
                item = self.table.item(row, column)
                if item is not None and not item.toolTip():
                    item.setToolTip(item.text())
        needed = sum(self.table.columnWidth(column) for column in range(self.table.columnCount()))
        needed += self.table.verticalHeader().width() + 2 * self.table.frameWidth()
        margins = self.layout().contentsMargins()
        needed += margins.left() + margins.right() + 8
        screen = self.screen().availableGeometry().width() if self.screen() else 1366
        self.setMinimumWidth(min(needed, max(900, screen - 80)))
        self.resize(self.minimumWidth(), self.height())

    def preview_candidate(self, row, _column, _previous_row, _previous_column):
        if row < 0 or self.table.item(row, 0) is None:
            self.candidate_preview.setText(
                _t("Candidate preview only. No installation target is selected or saved.")
            )
            return
        values = [
            self.table.item(row, column).text() if self.table.item(row, column) else ""
            for column in range(self.table.columnCount())
        ]
        self.candidate_preview.setText(_n(_t(
            "PREVIEW ONLY — not an installation target and not saved. "
            "Device: {} | Raw capacity: {} bytes | Model/transport: {} | "
            "Mountpoints: {} | Protection: {} | Capacity: {}. "
            "A fresh scan and a separate future confirmation would still be required."
        ).format(*values)))

    def refresh(self):
        self.refresh_button.setEnabled(False)
        try:
            disks = self.reader()
            if not isinstance(disks, list):
                raise ValueError(_t("Inventory reader returned an invalid result"))
            snapshot_delta = None
            if self.previous_inventory is not None:
                snapshot_delta = compare_storage_snapshots(self.previous_inventory, disks)
            self.previous_inventory = [dict(disk) for disk in disks]
            estimates = estimate_install_capacity(
                disks,
                self.required_gib.value() * (1024 ** 3),
                self.reserve_gib.value() * (1024 ** 3),
            )
            self.table.clearSelection()
            self.table.setCurrentCell(-1, -1)
            self.candidate_preview.setText(
                _t("Candidate preview only. No installation target is selected or saved.")
            )
            self.table.setRowCount(len(disks))
            for row, (disk, estimate) in enumerate(zip(disks, estimates)):
                if not isinstance(disk, dict):
                    raise ValueError(_t("Inventory contains an invalid device record"))
                # A device path is Latin. Without isolation an Arabic cell moves the
                # leading slash to the end ("dev/nvme0n1/"), and this is the column a
                # person reads to know which disk he is looking at.
                device = _isolate(str(disk["path"]))
                size = str(disk["size_bytes"])
                capacity = _isolate(_capacity(disk["size_bytes"]))
                identity = " / ".join(
                    part for part in (str(disk.get("model", "")), str(disk.get("transport", "")))
                    if part
                )
                # A path list is Latin: without isolation an Arabic cell reorders it
                # from "/, /home" to "home/, /", which reads like a different disk.
                mounts = _isolate(", ".join(disk.get("mountpoints", [])) or _t("None"))
                if disk.get("protected"):
                    protection = _t("PROTECTED — ") + (
                        ", ".join(_t(r) for r in disk.get("protection_reasons", [])) or _t("manual review required")
                    )
                elif disk.get("manual_selection_allowed"):
                    protection = _t("Unprotected snapshot — review required")
                else:
                    protection = _t("Not eligible for consideration")
                capacity_status = {
                    "protected-or-ineligible": _t("Not assessed — protected / ineligible"),
                    "insufficient-raw-capacity": _t("Below raw-capacity threshold"),
                    "raw-capacity-meets-threshold": _t("Raw capacity meets threshold only"),
                }[estimate["status"]]
                for column, value in enumerate(
                    (device, capacity, identity, mounts, protection, capacity_status)
                ):
                    item = QTableWidgetItem(value)
                    if column == 1:
                        # The exact byte count stays available, in the tooltip and in
                        # the preview line, without being the thing the column shows.
                        item.setToolTip("{} {}".format(_isolate(size), _t("bytes")))
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.table.setItem(row, column, item)
            self._fit_columns()
            self._fit_height()
            status = "{} {}".format(
                _read_line(len(disks)),
                _t("Threshold: {} GiB + {} GiB reserve. Raw capacity only — "
                   "not free space or target approval.").format(
                    # Quoted exactly as the two boxes above show them, so the sentence
                    # and the field a person just typed cannot disagree.
                    self.required_gib.value(), self.reserve_gib.value()),
            )
            if snapshot_delta is None:
                status += _t(" No previous successful snapshot to compare.")
            else:
                status += _t(
                    " Since previous scan: {} added, {} removed, {} identity-field "
                    "changes, {} safety-state changes. Available attributes only; "
                    "a matching snapshot is NOT stable hardware identity."
                ).format(
                    len(snapshot_delta["added"]),
                    len(snapshot_delta["removed"]),
                    len(snapshot_delta["identity_changed"]),
                    len(snapshot_delta["safety_state_changed"]),
                )
            self.status.setText(_n(status))
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
            self.table.setRowCount(0)
            self.table.setFixedHeight(self.table.horizontalHeader().height() + 2 * self.table.frameWidth())
            self.table.clearSelection()
            self.table.setCurrentCell(-1, -1)
            self.preview_candidate(-1, -1, -1, -1)
            self.status.setText(_n(_t("Storage inventory unavailable: {}").format(error)))
        finally:
            self.refresh_button.setEnabled(True)
