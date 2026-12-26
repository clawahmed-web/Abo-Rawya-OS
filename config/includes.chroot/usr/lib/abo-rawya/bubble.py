"""The Abo Rawya island: one floating element at the top of the screen.

Collapsed it is a pill that holds the companion, the brand and the clock.
Expanded it carries the shortcuts, the system line and the companion's home
controls, which used to live in a separate window underneath it. When a window
is maximized it shrinks to a thin line and comes back on hover, so it never
covers anyone's title bar.

The companion process owns the island, so the home and the mascot are the same
thing rather than three windows stacked on top of each other.
"""
import json
import sys
from pathlib import Path

from PyQt6.QtCore import QDateTime, QProcess, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMenu, QProgressBar,
                             QPushButton, QSlider, QVBoxLayout, QWidget)

from preferences import load, save
from file_manager import launch_plan as file_manager_plan
from theme_store import all_themes
from themes import AURORA
from system_status import read_status, label
from bubble_layout import (ISLAND_PADDING, ISLAND_RADIUS, island_rect_state,
                           island_state, mascot_rect)
from localization import (apply_direction, apply_font, clock_text, is_rtl,
                          load_language, save_language, translate)
from mascot_render import mascot_pixmap
import island_tasks
import island_windows

SHORTCUT_ICONS = Path(__file__).resolve().parents[2] / "share/icons/hicolor/scalable/apps"
GLASS_ALPHA = 205
SLIM_ALPHA = 150

# A maximized window means the top of the screen is in use. The island asks
# KWin; if the answer never arrives it stays in its normal shape rather than
# disappearing on a guess.
WINDOW_SCRIPT = (
    "const ws = workspace.windowList ? workspace.windowList() : workspace.clientList();"
    "const skip = ['Abo Rawya Island', 'Abshdy Mascot', 'Abshdy — Home'];"
    "print('WINDOWS:' + JSON.stringify(ws.filter(w => w.visible && skip.indexOf(w.caption) === -1)"
    ".map(w => ({id: w.internalId.toString(), title: w.caption,"
    " x: w.frameGeometry.x, y: w.frameGeometry.y,"
    " w: w.frameGeometry.width, h: w.frameGeometry.height, visible: w.visible}))));"
)

MAXIMIZED_SCRIPT = (
    "const cs = workspace.windowList ? workspace.windowList() : workspace.clientList();"
    "print(cs.some(c => c.maximizeMode > 0 && c.visible) ? 'MAX' : 'FREE');"
)


def _brand_shortcut(button, name):
    icon = QIcon(str(SHORTCUT_ICONS / f"abo-rawya-{name}.svg"))
    if not icon.isNull():
        button.setIcon(icon)
        button.setIconSize(QSize(16, 16))


class MascotPortrait(QLabel):
    """The companion's picture inside the island; dragging it out sets it free."""

    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.pressing = False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Drag the companion onto the screen")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.pressing = True
            self.owner.detaching = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.pressing:
            self.owner.follow_pointer()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.pressing:
            self.pressing = False
            self.owner.detaching = False
            self.owner.release_companion()
            event.accept()
            return
        super().mouseReleaseEvent(event)


class Island(QWidget):
    def __init__(self, launcher=None, status_provider=read_status, mascot=None,
                 window_provider=None):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Abo Rawya Island")
        self.setAccessibleName("Abo Rawya island")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAcceptDrops(True)
        self.launcher = launcher or QProcess.startDetached
        self.language = load_language()
        self.status_provider = status_provider
        self.mascot = mascot
        self.prefs = load()
        self.species = self.prefs["mascot_species"]
        self.form = self.prefs["mascot_form"]
        self.maximized = False
        self.pinned = False
        self.window_provider = window_provider
        self.dwell = {}
        self.adopted = {}
        self.last_windows = []
        self.shape = "collapsed"
        self.blur_requested = False
        self.apply_theme()

        panel = QVBoxLayout(self)
        panel.setContentsMargins(ISLAND_PADDING, 6, ISLAND_PADDING, 6)
        panel.setSpacing(4)

        row = QHBoxLayout()
        row.setSpacing(8)
        panel.addLayout(row)
        self.detaching = False
        self.mascot_label = MascotPortrait(self)
        self.mascot_label.setObjectName("islandMascot")
        self.mascot_label.setAccessibleName("Abshdy companion")
        self.mascot_label.setFixedSize(40, 40)
        row.addWidget(self.mascot_label)
        brand = QLabel("RAWYA")
        brand.setObjectName("brand")
        row.addWidget(brand)
        self.clock = QLabel()
        self.clock.setObjectName("islandClock")
        row.addWidget(self.clock)
        row.addStretch()
        # A small round chevron rather than a word: at 52px tall a word button
        # took more room than the companion it sits next to.
        self.expand = QPushButton("⋯")
        self.expand.setObjectName("islandMore")
        self.expand.setFixedHeight(24)
        self.expand.setMaximumWidth(34)
        self.expand.setAccessibleName("Expand the island")
        self.expand.clicked.connect(self.toggle)
        row.addWidget(self.expand)
        hide = self.close_button = QPushButton("×")
        hide.setObjectName("islandClose")
        hide.setAccessibleName("Close the island")
        hide.clicked.connect(self.close)
        row.addWidget(hide)

        self.shortcuts = QWidget()
        self.shortcuts.setObjectName("islandShortcuts")
        extra = QHBoxLayout(self.shortcuts)
        extra.setContentsMargins(0, 0, 0, 0)
        panel.addWidget(self.shortcuts)
        self.shortcut_buttons = {}
        for title, module, icon in (("Workspace", "hub.py", "workspace"),
                                    ("Mascot Studio", "mascot_studio.py", "mascot-studio"),
                                    ("Runtime", "runtime_window.py", "runtime"),
                                    ("Design", "settings.py", "design")):
            button = QPushButton(title)
            button.clicked.connect(lambda _=False, m=module: self.open_component(m))
            extra.addWidget(button)
            self.shortcut_buttons[title] = button
            _brand_shortcut(button, icon)
        files = QPushButton("Files")
        files.clicked.connect(self.open_files)
        extra.addWidget(files)
        self.shortcut_buttons["Files"] = files
        _brand_shortcut(files, "files")
        self.language_button = QPushButton()
        self.language_button.setAccessibleName("Switch interface language")
        self.language_button.clicked.connect(self.toggle_language)
        extra.addWidget(self.language_button)

        self.system_label = QLabel()
        panel.addWidget(self.system_label)
        self.system_label.hide()

        self.tasks_box = QWidget()
        self.tasks_box.setObjectName("islandTasks")
        self.tasks_layout = QVBoxLayout(self.tasks_box)
        self.tasks_layout.setContentsMargins(0, 0, 0, 0)
        self.tasks_layout.setSpacing(3)
        panel.addWidget(self.tasks_box)
        self.tasks_box.hide()
        self.task_rows = {}
        self.announced = set()

        self.home_controls = QWidget()
        home = QHBoxLayout(self.home_controls)
        home.setContentsMargins(0, 0, 0, 0)
        panel.addWidget(self.home_controls)
        self.hunger = QProgressBar()
        self.hunger.setRange(0, 100)
        home.addWidget(self.hunger)
        self.feed_button = QPushButton()
        self.feed_button.clicked.connect(self.feed)
        home.addWidget(self.feed_button)
        self.refill_button = QPushButton()
        self.refill_button.clicked.connect(self.refill)
        home.addWidget(self.refill_button)
        self.home_controls.setVisible(self.mascot is not None)

        self.opacity_controls = QWidget()
        controls = QHBoxLayout(self.opacity_controls)
        controls.setContentsMargins(0, 0, 0, 0)
        panel.addWidget(self.opacity_controls)
        self.opacity_label = QLabel("Opacity")
        controls.addWidget(self.opacity_label)
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(35, 100)
        self.opacity.setValue(self.prefs["bubble_opacity"])
        controls.addWidget(self.opacity)
        self.opacity.valueChanged.connect(self.set_opacity)

        # Kept so callers (and the theme tests) can read the palette the island
        # is drawing with; the island paints itself.
        self.body = self
        self.shortcuts.hide()
        self.opacity_controls.hide()
        self.retranslate()
        self.refresh_mascot()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.maximize_timer = QTimer(self)
        self.maximize_timer.timeout.connect(self.poll_desktop)
        self.maximize_timer.start(2500)
        self.apply_shape("collapsed", force=True)
        self.tick()

    # --- shape -----------------------------------------------------------
    def desired_shape(self):
        return island_state(self.maximized, self.underMouse(), self.pinned)

    def apply_shape(self, shape, force=False):
        if shape == self.shape and not force:
            return
        self.shape = shape
        expanded = shape == "expanded"
        for widget in (self.shortcuts, self.system_label, self.opacity_controls):
            widget.setVisible(expanded)
        self.home_controls.setVisible(expanded and self.mascot is not None)
        self.tasks_box.setVisible(expanded and bool(self.task_rows))
        self.mascot_label.setVisible(shape != "slim")
        self.clock.setVisible(shape != "slim")
        self.expand.setVisible(shape != "slim")
        self.close_button.setVisible(shape != "slim")
        if expanded:
            self.refresh_status()
            self.refresh_home()
        self.place()
        self.update()

    def place(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geometry = screen.availableGeometry()
        x, y, width, height = island_rect_state(geometry.x(), geometry.y(),
                                                geometry.width(), self.shape)
        self.setFixedSize(width, height)
        self.move(x, y)

    def enterEvent(self, event):
        self.apply_shape(self.desired_shape())
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.apply_shape(self.desired_shape())
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.shape == "slim":
            self.pinned = not self.pinned
            self.apply_shape(self.desired_shape())
        super().mousePressEvent(event)

    def poll_desktop(self):
        self.poll_maximized()
        self.poll_windows()

    def window_list(self):
        """The open windows from KWin, or None when KWin did not answer.

        None and [] are different: an empty list means every window is closed,
        which is how an adopted window's task finishes.
        """
        if self.window_provider is not None:
            return self.window_provider()
        process = QProcess(self)
        process.start("gdbus", ["call", "--session", "--dest", "org.kde.KWin",
                                "--object-path", "/KWin",
                                "--method", "org.kde.KWin.evaluateScript",
                                WINDOW_SCRIPT])
        if not process.waitForFinished(1500):
            process.kill()
            return None
        reply = bytes(process.readAllStandardOutput()).decode("utf-8", "replace")
        start = reply.find("[", reply.find("WINDOWS:"))
        end = reply.rfind("]")
        if start < 0 or end <= start:
            return None
        try:
            windows = json.loads(reply[start:end + 1])
        except ValueError:
            return None
        return [window for window in windows if isinstance(window, dict)]

    def poll_windows(self):
        """A window that comes to rest on the island is adopted, and let go when it closes."""
        windows = self.window_list()
        if windows is None:
            return
        # The companion reads this instead of asking KWin on every frame.
        self.last_windows = windows
        geometry = (self.x(), self.y(), self.width(), self.height())
        chosen = island_windows.candidate(windows, geometry, self.dwell)
        if chosen is not None and chosen.get("id") not in self.adopted.values():
            task_id = island_tasks.add(str(chosen.get("title") or "window"), kind="window")
            self.adopted[task_id] = chosen.get("id")
            self.pinned = True
            self.apply_shape("expanded")
            self.refresh_tasks()
        for task_id, window_id in list(self.adopted.items()):
            if not island_windows.still_open(window_id, windows):
                island_tasks.finish(task_id, detail=str(window_id))
                self.adopted.pop(task_id, None)

    def poll_maximized(self):
        """Ask KWin whether a maximized window owns the top of the screen."""
        if self.mascot is None and self.shape == "expanded":
            return
        process = QProcess(self)
        process.start("gdbus", ["call", "--session", "--dest", "org.kde.KWin",
                                "--object-path", "/KWin",
                                "--method", "org.kde.KWin.evaluateScript",
                                MAXIMIZED_SCRIPT])
        if not process.waitForFinished(1500):
            process.kill()
            return
        reply = bytes(process.readAllStandardOutput()).decode("utf-8", "replace")
        if "MAX" in reply:
            self.maximized = True
        elif "FREE" in reply:
            self.maximized = False
        else:
            return
        self.apply_shape(self.desired_shape())

    # --- tasks the island watches ---------------------------------------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.pinned = True
            self.apply_shape("expanded")
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        urls = [url.toString() for url in event.mimeData().urls() if url.isValid()]
        if not urls:
            event.ignore()
            return
        for url in urls:
            island_tasks.transfer_in_background(url)
        self.pinned = True
        self.apply_shape("expanded")
        self.refresh_tasks()
        event.acceptProposedAction()

    def refresh_tasks(self):
        tasks = island_tasks.load()
        signature = tuple((task.get("id"), task.get("state"),
                           round(float(task.get("progress") or 0), 2), task.get("label"))
                          for task in tasks)
        if signature != getattr(self, "task_signature", None):
            self.task_signature = signature
            self.rebuild_task_rows(tasks)
        self.announce_finished(tasks)
        return tasks

    def rebuild_task_rows(self, tasks):
        for row in self.task_rows.values():
            row.setParent(None)
        self.task_rows = {}
        for task in tasks:
            row = QWidget()
            line = QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(6)
            state = task.get("state")
            label = str(task.get("label", ""))
            if state == "done":
                label = "✓ " + label
            elif state == "failed":
                label = "⚠ " + label
            name = QLabel(label)
            name.setObjectName("islandTaskLabel")
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setFixedHeight(10)
            if state == "done":
                bar.setValue(100)
            elif state == "failed":
                bar.setValue(0)
            elif task.get("progress") is None:
                bar.setRange(0, 0)
            else:
                bar.setValue(round(float(task["progress"]) * 100))
            line.addWidget(name, 1)
            line.addWidget(bar, 2)
            self.tasks_layout.addWidget(row)
            self.task_rows[task["id"]] = row
        self.tasks_box.setVisible(bool(tasks) and self.shape == "expanded")

    def announce_finished(self, tasks):
        """A finished task is the companion's cue to come out and say so."""
        for task in tasks:
            if task.get("state") not in ("done", "failed") or task["id"] in self.announced:
                continue
            self.announced.add(task["id"])
            key = "task_done" if task.get("state") == "done" else "task_failed"
            message = translate(key, self.language) + str(task.get("label", ""))
            if self.mascot is not None:
                try:
                    self.mascot.show_feedback("happy" if task.get("state") == "done" else "surprised",
                                              message)
                except (AttributeError, RuntimeError):
                    pass
            self.pinned = True
            self.apply_shape("expanded")

    # --- keyboard --------------------------------------------------------
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.toggle()
            return
        if event.key() == Qt.Key.Key_Escape:
            if self.shape == "expanded":
                self.pinned = False
                self.apply_shape("collapsed")
            return
        super().keyPressEvent(event)

    # --- painting --------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        theme = self.active_theme
        surface = QColor(theme.surface)
        radius = 3 if self.shape == "slim" else ISLAND_RADIUS
        if self.shape == "slim":
            surface.setAlpha(SLIM_ALPHA)
        else:
            surface.setAlpha(GLASS_ALPHA)
        border = QColor(theme.accent)
        border.setAlpha(120 if self.shape != "slim" else 160)
        painter.setPen(QPen(border, 1))
        painter.setBrush(surface)
        painter.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), radius, radius)
        painter.end()

    def showEvent(self, event):
        super().showEvent(event)
        if not self.blur_requested:
            self.blur_requested = True
            # KWin blurs a translucent window that carries this property. If
            # nothing answers, the island is simply a clean translucent shape.
            QProcess.startDetached("xprop", ["-id", str(int(self.winId())),
                                             "-f", "_KDE_NET_WM_BLUR_BEHIND_REGION", "32c",
                                             "-set", "_KDE_NET_WM_BLUR_BEHIND_REGION", ""])

    def apply_theme(self):
        theme = all_themes().get(load()["theme"], AURORA)
        self.active_theme = theme
        self.setStyleSheet(
            f"QLabel{{color:{theme.text};background:transparent;}}"
            f"QLabel#brand{{font-weight:800;letter-spacing:1px;}}"
            f"QPushButton{{background:{theme.accent};color:{theme.text};border:0;"
            f"border-radius:{theme.radius}px;padding:6px 10px;}}"
            f"QPushButton:hover{{background:{theme.hover};}}"
            f"QWidget#islandShortcuts QPushButton{{padding:5px 4px;}}"
            f"QPushButton#islandClose{{background:transparent;padding:2px 8px;}}"
            f"QPushButton#islandMore{{background:{theme.accent};padding:0;border-radius:12px;font-weight:700;}}"
            f"QPushButton#islandClose:hover{{background:{theme.hover};}}")
        return theme

    # --- content ---------------------------------------------------------
    def refresh_mascot(self):
        pixmap = mascot_pixmap(self.species, self.form, 34)
        if pixmap is None or pixmap.isNull():
            self.mascot_label.clear()
            return False
        self.mascot_label.setPixmap(pixmap)
        return True

    def refresh_home(self):
        if self.mascot is None:
            return
        nutrition = getattr(self.mascot, "nutrition", None)
        if nutrition is None:
            self.home_controls.setVisible(False)
            return
        self.hunger.setValue(round(nutrition.fullness))
        self.hunger.setToolTip(nutrition.label)
        self.feed_button.setEnabled(nutrition.basket > 0 and nutrition.fullness < 95
                                    and not getattr(self.mascot, "feedback_until", None))
        self.refill_button.setEnabled(nutrition.basket < 4)

    def feed(self):
        if self.mascot is not None:
            self.mascot.feed_virtual()
            self.refresh_home()

    def refill(self):
        if self.mascot is not None:
            self.mascot.nutrition.refill()
            self.refresh_home()

    def follow_pointer(self):
        """The companion follows the pointer while it is being dragged out."""
        if self.mascot is None:
            return False
        position = QCursor.pos()
        self.mascot.move(position.x() - self.mascot.width() // 2,
                         position.y() - self.mascot.height() // 2)
        self.mascot.show()
        return True

    def release_companion(self):
        """Leave the companion where it was dropped; it does not walk home."""
        if self.mascot is None:
            return False
        screen = QApplication.primaryScreen()
        if screen is not None:
            geometry = screen.availableGeometry()
            x = min(max(self.mascot.x(), geometry.x()), geometry.right() - self.mascot.width())
            y = min(max(self.mascot.y(), geometry.y()), geometry.bottom() - self.mascot.height())
            self.mascot.move(x, y)
            self.mascot.state.x = max(0, x - geometry.x())
            self.mascot.state.y = max(0, y - geometry.y())
        self.mascot.state.paused = False
        self.mascot.show()
        return True

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        out = menu.addAction("Send the companion onto the screen")
        home = menu.addAction("Bring the companion home")
        chosen = menu.exec(event.globalPos())
        if chosen == out:
            self.release_companion()
        elif chosen == home:
            self.recall()

    def recall(self):
        """Bring the walking companion onto the island and hold it there."""
        if self.mascot is None:
            return False
        self.pinned = True
        self.apply_shape("expanded")
        screen = QApplication.primaryScreen()
        if screen is None:
            return False
        geometry = screen.availableGeometry()
        x = self.x() + (self.width() - self.mascot.width()) // 2
        y = self.y() + self.height() - self.mascot.height()
        self.mascot.state.x = max(0, x - geometry.x())
        self.mascot.state.y = max(0, y - geometry.y())
        self.mascot.state.paused = True
        self.mascot.move(x, y)
        self.mascot.show()
        self.mascot.raise_()
        return True

    def closeEvent(self, event):
        if self.mascot is not None and getattr(self.mascot, "home", None) is self:
            self.mascot.home = None
        super().closeEvent(event)

    def refresh_status(self):
        if self.system_label.isHidden():
            return
        self.system_label.setText(label(self.status_provider(), self.language))

    def tick(self):
        self.clock.setText(clock_text(QDateTime.currentDateTime(), self.language))
        self.refresh_status()
        self.refresh_tasks()
        theme = all_themes().get(load()["theme"], AURORA)
        if getattr(self.active_theme, "id", None) != getattr(theme, "id", None):
            self.apply_theme()
            self.update()
        prefs = load()
        if (prefs["mascot_species"], prefs["mascot_form"]) != (self.species, self.form):
            self.species, self.form = prefs["mascot_species"], prefs["mascot_form"]
            self.refresh_mascot()

    def toggle_shortcuts(self):
        """Open or close the expanded island; the shortcuts live in there."""
        self.pinned = self.shape != "expanded"
        self.apply_shape(self.desired_shape())
        return self.pinned

    def toggle(self):
        self.pinned = not self.pinned
        self.apply_shape(self.desired_shape())

    def set_opacity(self, value):
        self.setWindowOpacity(value / 100)
        prefs = load()
        prefs["bubble_opacity"] = value
        save(prefs)

    def toggle_language(self):
        try:
            save_language("en" if is_rtl(self.language) else "ar")
        except (OSError, ValueError):
            return False
        self.language = load_language()
        self.retranslate()
        self.apply_shape(self.shape, force=True)
        return True

    def retranslate(self):
        def text(key):
            return translate(key, self.language)
        expand_label = text("bubble_less") if self.shape == "expanded" else text("bubble_more")
        self.expand.setAccessibleName(expand_label)
        self.expand.setToolTip(expand_label)
        self.close_button.setText(text("bubble_close"))
        self.close_button.setAccessibleName(text("bubble_close_hint"))
        self.opacity_label.setText(text("opacity"))
        self.hunger.setFormat(text("fullness"))
        self.feed_button.setText(text("feed_snack"))
        self.refill_button.setText(text("refill_bowl"))
        for key, string_key in (("Workspace", "workspace"), ("Mascot Studio", "mascot_studio"),
                                ("Runtime", "runtime"), ("Design", "design"), ("Files", "files")):
            if key in self.shortcut_buttons:
                self.shortcut_buttons[key].setText(text(string_key))
        self.language_button.setText("English" if is_rtl(self.language) else "العربية")
        self.language_button.setToolTip(text("language"))
        apply_font(self, self.language)
        apply_direction(self, self.language)
        self.tick()

    def open_files(self):
        try:
            program, args = file_manager_plan(load()["file_manager"])
            ok, _ = self.launcher(program, list(args))
            self.shortcut_buttons["Files"].setToolTip(
                translate("files_opened" if ok else "files_unavailable", self.language))
            return bool(ok)
        except (OSError, RuntimeError, ValueError) as exc:
            self.shortcut_buttons["Files"].setToolTip(str(exc))
            return False

    def open_component(self, module):
        if module not in ("hub.py", "mascot_studio.py", "runtime_window.py", "settings.py"):
            return False
        try:
            ok, _ = self.launcher("/usr/bin/python3", [str(Path(__file__).with_name(module))])
            return bool(ok)
        except (OSError, RuntimeError):
            return False


Bubble = Island


def main():
    app = QApplication(sys.argv)
    if not load()["bubble_enabled"]:
        return 0
    island = Island()
    island.show()
    island.place()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
