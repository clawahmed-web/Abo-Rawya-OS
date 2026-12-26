"""Read-only storage inventory and raw-capacity estimate dialog."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QSpinBox,
)
from install_storage_preflight import (collect_storage_inventory, estimate_install_capacity, compare_storage_snapshots)
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font,digits as _digits


def _t(text):
    return _bridge(text,_load_language())


def _n(text):
    return _digits(text,_load_language())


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
            _t("Device"), _t("Raw capacity (bytes)"), _t("Model / transport"),
            _t("Mountpoints"), _t("Protection"), _t("Capacity estimate"),
        ])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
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
                device = str(disk["path"])
                size = str(disk["size_bytes"])
                identity = " / ".join(
                    part for part in (str(disk.get("model", "")), str(disk.get("transport", "")))
                    if part
                )
                mounts = ", ".join(disk.get("mountpoints", [])) or _t("None")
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
                    (device, _n(size), identity, mounts, protection, capacity_status)
                ):
                    item = QTableWidgetItem(value)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.table.setItem(row, column, item)
            self.table.resizeRowsToContents()
            self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            header = self.table.horizontalHeader().height()
            rows = sum(self.table.rowHeight(r) for r in range(self.table.rowCount()))
            self.table.setFixedHeight(header + rows + 2 * self.table.frameWidth() + 2)
            status = _t(
                "{} disk(s) read. Threshold: {} GiB + {} GiB reserve. "
                "Raw capacity only — not free space or target approval."
            ).format(len(disks), self.required_gib.value(), self.reserve_gib.value())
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
