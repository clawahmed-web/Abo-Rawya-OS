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
import shutil
import sys
from pathlib import Path

from PyQt6.QtCore import QDateTime, QPointF, QProcess, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import (QColor, QCursor, QGuiApplication, QIcon, QImage, QLinearGradient, QPainter,
                         QPainterPath, QPen, QRadialGradient)
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMenu, QProgressBar,
                             QPushButton, QSlider, QVBoxLayout, QWidget)

from preferences import load, save
from file_manager import launch_plan as file_manager_plan
from theme_store import all_themes
from themes import AURORA
from system_status import read_status, label
from bubble_layout import (ISLAND_PADDING, ISLAND_RADIUS, island_rect_state,
                           island_size, island_state, mascot_rect)
from localization import (apply_direction, apply_font, clock_text, is_rtl,
                          load_language, save_language, translate)
from mascot_render import shaded_pixmap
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


def human_size(value):
    try:
        size = float(value)
    except (TypeError, ValueError):
        return "—"
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} GB"


def _brand_shortcut(button, name):
    icon = QIcon(str(SHORTCUT_ICONS / f"abo-rawya-{name}.svg"))
    if not icon.isNull():
        button.setIcon(icon)
        button.setIconSize(QSize(16, 16))



# --- shape ---------------------------------------------------------------
# Continuous corners: an iOS-style squircle, not a circular arc. Sampling a
# superellipse keeps the curve continuous where a rounded rect would show a
# seam between the straight edge and the corner.
SQUIRCLE_POWER = 5.0
SHADOW_MARGIN = 48
SHADOW_OFFSET = 8
SHADOW_BLUR = 32
COLLAPSED_RADIUS = None  # a pill: half the height
EXPANDED_RADIUS = 28
HOVER_SCALE = 1.02


def _corner(cx, cy, radius, start_deg, end_deg, samples):
    """Points along one corner, shaped as a superellipse instead of a circle."""
    import math

    points = []
    for index in range(samples + 1):
        angle = math.radians(start_deg + (end_deg - start_deg) * index / samples)
        cosine, sine = math.cos(angle), math.sin(angle)
        shaped_x = math.copysign(abs(cosine) ** (2.0 / SQUIRCLE_POWER), cosine)
        shaped_y = math.copysign(abs(sine) ** (2.0 / SQUIRCLE_POWER), sine)
        points.append((cx + radius * shaped_x, cy - radius * shaped_y))
    return points


def squircle_points(rect, radius, samples=14):
    """The outline as ordered points, walked clockwise from the top middle."""
    x, y, width, height = rect.x(), rect.y(), rect.width(), rect.height()
    radius = max(0.0, min(radius, min(width, height) / 2))
    if radius <= 0.5:
        return [(x, y), (x + width, y), (x + width, y + height), (x, y + height)]
    right, bottom = x + width - radius, y + height - radius
    points = [(x + width / 2, y), (right, y)]
    points += _corner(right, y + radius, radius, 90, 0, samples)
    points.append((x + width, bottom))
    points += _corner(right, bottom, radius, 0, -90, samples)
    points.append((x + radius, y + height))
    points += _corner(x + radius, bottom, radius, -90, -180, samples)
    points.append((x, y + radius))
    points += _corner(x + radius, y + radius, radius, 180, 90, samples)
    return points


def path_from_points(points, closed=True):
    from PyQt6.QtGui import QPainterPath

    path = QPainterPath()
    if not points:
        return path
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    if closed:
        path.closeSubpath()
    return path


def squircle_path(rect, radius, samples=14):
    """A continuous-corner rounded rect, walked clockwise from the top middle."""
    return path_from_points(squircle_points(rect, radius, samples))


def arc_path(points, fraction):
    """The first part of the outline, measured by distance from the top middle."""
    import math

    if not points or fraction <= 0:
        from PyQt6.QtGui import QPainterPath
        return QPainterPath()
    closed = points + [points[0]]
    lengths = [math.dist(closed[index], closed[index + 1]) for index in range(len(closed) - 1)]
    target = max(0.0, min(1.0, float(fraction))) * sum(lengths)
    walked = 0.0
    kept = [points[0]]
    for index, length in enumerate(lengths):
        if walked + length >= target:
            ratio = 0 if length == 0 else (target - walked) / length
            start, end = closed[index], closed[index + 1]
            kept.append((start[0] + (end[0] - start[0]) * ratio,
                         start[1] + (end[1] - start[1]) * ratio))
            break
        walked += length
        kept.append(closed[index + 1])
    return path_from_points(kept, closed=False)


def shadow_image(width, height, radius, blur=SHADOW_BLUR):
    """A soft shadow for the shape, built small and scaled up.

    Qt has no blur primitive for a path, so the mask is drawn at a quarter of
    the size, box-blurred there, and scaled back up. The image is padded by the
    blur radius on every side, otherwise the shadow would be cut off at the
    shape's own edge and read as a dark box.
    """
    from PyQt6.QtGui import QImage, QPainter, QColor

    scale = 4
    pad = blur
    total_w, total_h = width + 2 * pad, height + 2 * pad
    small_w, small_h = max(4, total_w // scale), max(4, total_h // scale)
    mask = QImage(small_w, small_h, QImage.Format.Format_ARGB32)
    mask.fill(QColor(0, 0, 0, 0))
    painter = QPainter(mask)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(0, 0, 0, 255))
    painter.drawPath(squircle_path(QRectF(pad / scale, pad / scale,
                                          width / scale, height / scale),
                                   radius / scale))
    painter.end()
    blurred = _box_blur(mask, max(1, blur // (2 * scale)))
    return blurred.scaled(total_w, total_h, Qt.AspectRatioMode.IgnoreAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)


def _tint(image, alpha):
    """Colour the blurred alpha mask black at the requested opacity."""
    from PyQt6.QtGui import QImage

    out = QImage(image.width(), image.height(), QImage.Format.Format_ARGB32)
    out.fill(QColor(0, 0, 0, 0))
    painter = QPainter(out)
    painter.setOpacity(alpha / 255)
    painter.drawImage(0, 0, image)
    painter.end()
    return out


def _box_blur(image, radius):
    """Three passes of a box blur, which is a close enough gaussian here."""
    if radius < 1:
        return image
    width, height = image.width(), image.height()
    pixels = bytearray(image.bits().asstring(image.sizeInBytes()))
    stride = image.bytesPerLine()
    for _ in range(3):
        for y in range(height):
            row = y * stride
            total = 0
            counts = [0] * width
            for x in range(width):
                total += pixels[row + x * 4 + 3]
                counts[x] = total
            for x in range(width):
                left = max(0, x - radius)
                right = min(width - 1, x + radius)
                span = right - left + 1
                value = (counts[right] - (counts[left - 1] if left else 0)) // span
                pixels[row + x * 4 + 3] = value
        for x in range(width):
            total = 0
            counts = [0] * height
            for y in range(height):
                total += pixels[y * stride + x * 4 + 3]
                counts[y] = total
            for y in range(height):
                top = max(0, y - radius)
                bottom = min(height - 1, y + radius)
                span = bottom - top + 1
                value = (counts[bottom] - (counts[top - 1] if top else 0)) // span
                pixels[y * stride + x * 4 + 3] = value
    return QImage(bytes(pixels), width, height, stride, QImage.Format.Format_ARGB32).copy()


class Spring:
    """A spring, so the island opens and closes like something with weight."""

    def __init__(self, stiffness=380.0, damping=30.0):
        self.stiffness = stiffness
        self.damping = damping
        self.value = 0.0
        self.velocity = 0.0

    def step(self, target, seconds):
        force = -self.stiffness * (self.value - target) - self.damping * self.velocity
        self.velocity += force * seconds
        self.value += self.velocity * seconds
        if abs(self.value - target) < 0.001 and abs(self.velocity) < 0.01:
            self.value = target
            self.velocity = 0.0
            return target
        return self.value

    @property
    def settled(self):
        return abs(self.velocity) < 0.01



class ActivityDots(QWidget):
    """Three dots that move while something is running, still otherwise."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(30, 12)
        self.phase = 0
        self.running = True

    def advance(self, running):
        self.running = running
        if running:
            self.phase = (self.phase + 1) % 3
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        for index in range(3):
            if not self.running:
                alpha = 90
            else:
                alpha = 230 if index == self.phase else 90
            painter.setBrush(QColor(95, 211, 216, alpha))
            painter.drawEllipse(QPointF(4 + index * 10, 6), 2.2, 2.2)
        painter.end()


class StatCell(QWidget):
    """One reading: a quiet label and a value."""

    def __init__(self, title):
        super().__init__()
        self.setObjectName("islandStat")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 7)
        layout.setSpacing(1)
        self.title = QLabel(title)
        self.title.setObjectName("islandStatTitle")
        layout.addWidget(self.title)
        self.value = QLabel("—")
        self.value.setObjectName("islandStatValue")
        layout.addWidget(self.value)

    def set_value(self, text):
        self.value.setText(text)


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

        self.detaching = False
        self.expansion = Spring()
        self.thin = Spring()
        self.animating = False
        self.shadow_cache = {}
        self.hovered = False
        self.body = QWidget(self)
        self.body.setObjectName("islandBody")
        self.body.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        panel = QVBoxLayout(self.body)
        panel.setContentsMargins(ISLAND_PADDING, 6, ISLAND_PADDING, 6)
        panel.setSpacing(12)

        # Header. The companion and its name sit in the same place in both
        # states, so opening the island reads as the same element growing.
        row = QHBoxLayout()
        row.setSpacing(10)
        panel.addLayout(row)
        self.mascot_label = MascotPortrait(self)
        self.mascot_label.setAccessibleName("Abshdy companion")
        self.mascot_label.setFixedSize(40, 40)
        row.addWidget(self.mascot_label)
        names = QVBoxLayout()
        names.setSpacing(1)
        row.addLayout(names)
        brand = QLabel("RAWYA")
        brand.setObjectName("brand")
        names.addWidget(brand)
        self.subtitle = QLabel()
        self.subtitle.setObjectName("islandSubtitle")
        names.addWidget(self.subtitle)
        row.addStretch()
        self.activity = ActivityDots()
        row.addWidget(self.activity)
        self.percent = QLabel()
        self.percent.setObjectName("islandPercent")
        row.addWidget(self.percent)
        # Parented and never shown: an unparented label is its own top-level
        # window, so the first setVisible(True) in apply_shape put a stray clock
        # window in the middle of the desktop with a title bar around it.
        self.clock = QLabel(self)
        self.clock.hide()
        self.expand = QPushButton("⋯")
        self.expand.setObjectName("islandMore")
        self.expand.setFixedHeight(24)
        self.expand.setMaximumWidth(34)
        self.expand.setAccessibleName("Expand the island")
        self.expand.clicked.connect(self.toggle)
        row.addWidget(self.expand)
        self.close_button = QPushButton("×")
        self.close_button.setObjectName("islandClose")
        self.close_button.setAccessibleName("Close the island")
        self.close_button.clicked.connect(self.close)
        row.addWidget(self.close_button)

        # Three readings, the one thing the open island is for.
        self.stats = QWidget()
        self.stats.setObjectName("islandStats")
        stats_row = QHBoxLayout(self.stats)
        stats_row.setContentsMargins(0, 0, 0, 0)
        stats_row.setSpacing(8)
        panel.addWidget(self.stats)
        self.stat_cells = {}
        for key, title in (("cpu", "CPU"), ("ram", "RAM"), ("disk", "Disk")):
            cell = StatCell(title)
            stats_row.addWidget(cell)
            self.stat_cells[key] = cell

        # One task, as a block: name, percent, bar, and a line underneath.
        self.task_block = QWidget()
        self.task_block.setObjectName("islandTaskBlock")
        self.task_block.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        task_layout = QVBoxLayout(self.task_block)
        task_layout.setContentsMargins(14, 8, 14, 10)
        task_layout.setSpacing(6)
        panel.addWidget(self.task_block)
        task_head = QHBoxLayout()
        task_layout.addLayout(task_head)
        self.task_name = QLabel()
        self.task_name.setObjectName("islandTaskName")
        task_head.addWidget(self.task_name)
        task_head.addStretch()
        self.task_percent = QLabel()
        self.task_percent.setObjectName("islandTaskPercent")
        task_head.addWidget(self.task_percent)
        self.task_bar = QProgressBar()
        self.task_bar.setRange(0, 100)
        self.task_bar.setTextVisible(False)
        self.task_bar.setFixedHeight(5)
        task_layout.addWidget(self.task_bar)
        self.task_detail = QLabel()
        self.task_detail.setObjectName("islandTaskDetail")
        task_layout.addWidget(self.task_detail)
        self.task_block.hide()

        # Actions: one primary, the rest quiet.
        self.shortcuts = QWidget()
        self.shortcuts.setObjectName("islandShortcuts")
        extra = QHBoxLayout(self.shortcuts)
        extra.setContentsMargins(0, 0, 0, 0)
        extra.setSpacing(8)
        panel.addWidget(self.shortcuts)
        self.shortcut_buttons = {}
        for title, module, icon in (("Workspace", "hub.py", "workspace"),
                                    ("Mascot", "mascot_studio.py", "mascot-studio"),
                                    ("Files", None, "files"),
                                    ("Design", "settings.py", "design")):
            button = QPushButton(title)
            button.setObjectName("islandPrimary" if title == "Workspace" else "islandQuiet")
            if module is None:
                button.clicked.connect(self.open_files)
            else:
                button.clicked.connect(lambda _=False, m=module: self.open_component(m))
            extra.addWidget(button)
            self.shortcut_buttons[title] = button
            _brand_shortcut(button, icon)
        self.shortcuts.setProperty("files", "settings.py")
        extra.addStretch()
        self.language_button = QPushButton()
        self.language_button.setObjectName("islandQuiet")
        _brand_shortcut(self.language_button, "language")
        self.language_button.setAccessibleName("Switch interface language")
        self.language_button.clicked.connect(self.toggle_language)
        extra.addWidget(self.language_button)

        self.system_label = QLabel()
        self.system_label.hide()
        self.opacity_controls = QWidget()
        self.opacity_controls.hide()
        self.opacity_label = QLabel()
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(35, 100)
        self.opacity.setValue(self.prefs["bubble_opacity"])
        self.opacity.valueChanged.connect(self.set_opacity)
        self.home_controls = QWidget()
        self.home_controls.hide()
        # The feeding controls are not on the island any more; they stay
        # reachable from the companion's own menu, and keep working here.
        self.hunger = QProgressBar()
        self.hunger.setRange(0, 100)
        self.fullness_label = QLabel()
        self.feed_button = QPushButton()
        self.feed_button.clicked.connect(self.feed)
        self.refill_button = QPushButton()
        self.refill_button.clicked.connect(self.refill)
        self.tasks_box = QWidget()
        self.tasks_box.hide()
        self.tasks_layout = QVBoxLayout(self.tasks_box)
        self.task_rows = {}
        self.announced = set()

        # The body widget exists now, so the palette can reach it too.
        self.apply_theme()
        self.shortcuts.hide()
        self.opacity_controls.hide()
        # The body widget exists now, so the palette can reach it too.
        self.cpu_percent()
        self.apply_theme()
        self.retranslate()
        self.refresh_mascot()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.anim_timer = QTimer(self)
        self.anim_timer.setInterval(16)
        self.anim_timer.timeout.connect(self.step_animation)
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
        # The shape lands immediately; the spring drives the painted surface.
        # Resizing a widget a frame later reflows every child and clips labels
        # at large font scales, so the geometry is never left mid-animation.
        self.expansion.value = 1.0 if shape == "expanded" else 0.0
        self.expansion.velocity = 0.0
        self.thin.value = 1.0 if shape == "slim" else 0.0
        self.thin.velocity = 0.0
        self.animating = False
        if self.anim_timer.isActive():
            self.anim_timer.stop()
        expanded = shape == "expanded"
        for widget in (self.shortcuts, self.stats, self.subtitle):
            widget.setVisible(expanded)
        self.system_label.setVisible(False)
        self.opacity_controls.setVisible(False)
        self.percent.setVisible(not expanded)
        self.activity.setVisible(not expanded)
        # A hidden row must not be laid out at the pill's width: its buttons
        # would report a geometry narrower than their own label.
        self.shortcuts.setMaximumWidth(16777215 if expanded else 0)
        self.home_controls.setVisible(expanded and self.mascot is not None)
        self.refresh_mascot()
        self.tasks_box.setVisible(expanded and bool(self.task_rows))
        self.mascot_label.setVisible(shape != "slim")
        self.clock.setVisible(False)
        self.expand.setVisible(shape == "expanded")
        self.close_button.setVisible(shape == "expanded")
        self.task_block.setVisible(expanded and bool(self.current_task()))
        if expanded:
            self.refresh_status()
            self.refresh_home()
            self.refresh_stats()
            self.refresh_task_block()
        self.place()
        self.update()

    def body_size(self):
        width, height = self.surface_size()
        return int(round(width)), int(round(height))

    def content_size(self):
        """The island's size, measured from whatever it is showing right now.

        A fixed width and height clip Arabic labels and anything at a large
        font scale. The island grows to fit what it holds, up to the screen,
        in both states: the clock alone needs more room at 200% than the pill
        was ever given.
        """
        layout = self.body.layout() if hasattr(self, "body") else self.layout()
        if layout is None:
            return None
        layout.activate()
        hint = layout.sizeHint()
        base_w, base_h = island_size(self.shape == "expanded")
        width = max(base_w, hint.width())
        height = max(base_h, hint.height())
        screen = QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(width, available.width() - 2 * SHADOW_MARGIN - 8)
            height = min(height, available.height() - 2 * SHADOW_MARGIN - 8)
        return width, height

    def surface_size(self):
        """The visible island, without the margin the shadow needs."""
        expanded = self.expansion.value
        thin = self.thin.value
        collapsed_w, collapsed_h = island_size(False)
        wide_w, wide_h = island_size(True)
        measured = self.content_size()
        if measured is not None:
            collapsed_w = max(collapsed_w, measured[0])
            collapsed_h = max(collapsed_h, measured[1])
            wide_w, wide_h = max(wide_w, measured[0]), max(wide_h, measured[1])
        width = (collapsed_w + (wide_w - collapsed_w) * expanded) * (1 - thin) + 180 * thin
        height = (collapsed_h + (wide_h - collapsed_h) * expanded) * (1 - thin) + 6 * thin
        return width, height

    def surface_radius(self):
        width, height = self.surface_size()
        pill = height / 2
        radius = pill + (EXPANDED_RADIUS - pill) * self.expansion.value
        return max(1.0, radius * (1 - self.thin.value) + 3 * self.thin.value)

    def surface_rect(self):
        width, height = self.surface_size()
        if self.hovered and self.shape != "slim":
            width *= HOVER_SCALE
            height *= HOVER_SCALE
        return QRectF(SHADOW_MARGIN, SHADOW_MARGIN, width, height)

    def start_animation(self):
        self.animating = True
        if not self.anim_timer.isActive():
            self.anim_timer.start()

    def step_animation(self):
        target = 1.0 if self.shape == "expanded" else 0.0
        thin_target = 1.0 if self.shape == "slim" else 0.0
        self.expansion.step(target, 0.016)
        self.thin.step(thin_target, 0.016)
        self.place()
        self.update()
        if abs(self.expansion.value - target) < 0.001 and abs(self.thin.value - thin_target) < 0.001:
            self.animating = False
            self.anim_timer.stop()

    def place(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            return
        geometry = screen.availableGeometry()
        width, height = self.surface_size()
        x, y, _, _ = island_rect_state(geometry.x(), geometry.y(), geometry.width(), self.shape)
        total_w = int(round(width)) + 2 * SHADOW_MARGIN
        total_h = int(round(height)) + 2 * SHADOW_MARGIN
        if self.size() != QSize(total_w, total_h):
            self.setFixedSize(total_w, total_h)
        self.body.setGeometry(SHADOW_MARGIN, SHADOW_MARGIN,
                              int(round(width)), int(round(height)))
        self.move(int(round(x)) - SHADOW_MARGIN, int(round(y)) - SHADOW_MARGIN)

    def enterEvent(self, event):
        self.hovered = True
        self.apply_shape(self.desired_shape())
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hovered = False
        self.apply_shape(self.desired_shape())
        self.update()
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
        self.refresh_task_block()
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
        rect = self.surface_rect()
        radius = self.surface_radius()
        thin = self.thin.value > 0.5

        if not thin:
            # Two shadows: a wide soft one and a tight one that grounds the shape.
            wide = self.shadow_for(int(rect.width()), int(rect.height()), radius, SHADOW_BLUR, 115)
            if wide is not None:
                painter.drawImage(rect.topLeft() + QPointF(-SHADOW_BLUR, -SHADOW_BLUR + SHADOW_OFFSET), wide)
            near = self.shadow_for(int(rect.width()), int(rect.height()), radius, 8, 77, offset=2)
            if near is not None:
                painter.drawImage(rect.topLeft() + QPointF(-8, -8 + 2), near)

        path = squircle_path(rect, radius)
        glass = QColor(18, 18, 22)
        glass.setAlphaF(0.55 if not thin else 0.75)
        painter.fillPath(path, glass)

        # Light from above: the border is brighter at the top edge.
        border = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        top = 0.28 + (0.10 if self.hovered else 0.0)
        border.setColorAt(0.0, QColor(255, 255, 255, int(255 * top)))
        border.setColorAt(1.0, QColor(255, 255, 255, int(255 * 0.06)))
        painter.setPen(QPen(border, 1))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

        inset = squircle_path(rect.adjusted(1, 1, -1, -1), max(1.0, radius - 1))
        painter.setPen(QPen(QColor(255, 255, 255, 31), 1))
        painter.drawPath(inset)

        self.paint_progress(painter, rect, radius)
        self.paint_mascot_glow(painter)
        painter.end()

    def paint_progress(self, painter, rect, radius):
        """A 2px arc on the border itself, starting at the top."""
        task = None
        for candidate in island_tasks.load():
            if candidate.get("state") == "running":
                task = candidate
                break
        if task is None:
            return
        progress = task.get("progress")
        ring = QRectF(rect).adjusted(1, 1, -1, -1)
        accent = QColor(self.active_theme.accent)
        painter.setPen(QPen(accent, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        points = squircle_points(ring, radius - 1)
        track = QColor(255, 255, 255, 46)
        track_pen = QPen(track, 2)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.drawPath(path_from_points(points))
        fraction = 0.06 if progress is None else max(0.02, float(progress))
        arc = arc_path(points, fraction)
        glow = QColor(accent)
        glow.setAlpha(80)
        glow_pen = QPen(glow, 6)
        glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(glow_pen)
        painter.drawPath(arc)
        arc_pen = QPen(accent, 3)
        arc_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        arc_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(arc_pen)
        painter.drawPath(arc)

    def paint_mascot_glow(self, painter):
        """A faint blue halo so the companion sits in light, not on a card."""
        if self.thin.value > 0.5 or self.mascot_label.isHidden():
            return
        centre = self.mascot_label.mapTo(self, self.mascot_label.rect().center())
        radius = self.mascot_label.width() * 0.95
        glow = QRadialGradient(QPointF(centre), radius)
        glow.setColorAt(0.0, QColor(90, 140, 255, int(255 * 0.25)))
        glow.setColorAt(1.0, QColor(90, 140, 255, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(centre), radius, radius)

    def shadow_for(self, width, height, radius, blur=SHADOW_BLUR, alpha=115, offset=0):
        key = (width // 2, height // 2, int(radius), blur, alpha)
        if key not in self.shadow_cache:
            image = shadow_image(max(2, width), max(2, height), radius, blur)
            image = _tint(image, alpha)
            self.shadow_cache[key] = image
        return self.shadow_cache[key]

    def showEvent(self, event):
        super().showEvent(event)
        if not self.blur_requested:
            self.blur_requested = True
            # KWin blurs a translucent window that carries this property, and it
            # only reads it from an X11 window. On a Wayland session xprop
            # segfaults against the XWayland id it is handed, so it is not run
            # there at all: the island stays a clean translucent shape.
            if QGuiApplication.platformName() != "xcb":
                return
            QProcess.startDetached("xprop", ["-id", str(int(self.winId())),
                                             "-f", "_KDE_NET_WM_BLUR_BEHIND_REGION", "32c",
                                             "-set", "_KDE_NET_WM_BLUR_BEHIND_REGION", ""])

    def apply_theme(self):
        theme = all_themes().get(load()["theme"], AURORA)
        self.active_theme = theme
        sheet = (
            f"QLabel{{color:{theme.text};background:transparent;font-size:13px;font-weight:500;}}"
            f"QLabel#brand{{font-weight:800;letter-spacing:1px;}}"
            f"QPushButton{{background:{theme.accent};color:{theme.text};border:0;"
            f"border-radius:{theme.radius}px;padding:6px 10px;}}"
            f"QPushButton:hover{{background:{theme.hover};}}"
            f"QWidget#islandShortcuts QPushButton{{padding:5px 4px;}}"
            f"QPushButton#islandClose{{background:transparent;padding:2px 8px;}}"
            f"QProgressBar{{background:rgba(255,255,255,0.10);border:0;border-radius:5px;"
            f"height:10px;text-align:center;color:{theme.text};}}"
            f"QProgressBar::chunk{{background:{theme.accent};border-radius:5px;}}"
            f"QPushButton#islandMore{{background:{theme.accent};padding:0;border-radius:12px;font-weight:700;}}"
            f"QPushButton#islandClose:hover{{background:{theme.hover};}}"
            f"QPushButton#islandPrimary{{background:{theme.accent};color:#ffffff;"
            f"border-radius:11px;padding:8px 16px;font-weight:600;}}"
            f"QPushButton#islandPrimary:hover{{background:{theme.hover};}}"
            f"QPushButton#islandQuiet{{background:rgba(255,255,255,0.06);color:{theme.text};"
            f"border-radius:11px;padding:8px 14px;}}"
            f"QPushButton#islandQuiet:hover{{background:rgba(255,255,255,0.12);}}"
            f"QLabel#islandSubtitle{{color:rgba(255,255,255,0.55);font-size:11px;}}"
            f"QLabel#islandPercent{{color:rgba(255,255,255,0.55);font-size:11px;}}"
            f"QWidget#islandStat{{background:rgba(255,255,255,0.05);border-radius:12px;}}"
            f"QLabel#islandStatTitle{{color:rgba(255,255,255,0.45);font-size:9px;"
            f"letter-spacing:0.4px;}}"
            f"QLabel#islandStatValue{{color:{theme.text};font-size:12px;font-weight:600;}}"
            f"QWidget#islandTaskBlock{{background:rgba(255,255,255,0.06);border-radius:14px;}}"
            f"QLabel#islandTaskName{{color:{theme.text};font-size:12px;}}"
            f"QLabel#islandTaskPercent{{color:#5fd3d8;font-size:11px;font-weight:600;}}"
            f"QLabel#islandTaskDetail{{color:rgba(255,255,255,0.45);font-size:10px;}}")
        self.setStyleSheet(sheet)
        if hasattr(self, "body"):
            self.body.setStyleSheet(sheet)
        return theme

    # --- content ---------------------------------------------------------
    def refresh_mascot(self, size=None):
        if size is None:
            size = 52 if self.shape == "expanded" else 40
        self.mascot_label.setFixedSize(size, size)
        pixmap = shaded_pixmap(self.species, self.form, size)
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
        self.fullness_label.setText(f"{round(nutrition.fullness)}%")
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

    def current_task(self):
        for task in island_tasks.load():
            if task.get("state") == "running":
                return task
        return None

    def refresh_stats(self):
        status = self.status_provider()
        memory = getattr(status, "memory_percent", None)
        self.stat_cells["ram"].set_value(f"{memory}%" if memory is not None else "—")
        cpu = self.cpu_percent()
        self.stat_cells["cpu"].set_value(f"{cpu}%" if cpu is not None else "—")
        self.stat_cells["disk"].set_value(self.disk_percent())

    def cpu_percent(self):
        """Load between two reads of /proc/stat."""
        try:
            fields = Path("/proc/stat").read_text().split("\n", 1)[0].split()[1:]
            values = [int(value) for value in fields]
        except (OSError, ValueError, IndexError):
            return None
        idle = values[3] + (values[4] if len(values) > 4 else 0)
        total = sum(values)
        previous = getattr(self, "_cpu_sample", None)
        self._cpu_sample = (idle, total)
        if previous is None:
            return None
        idle_delta = idle - previous[0]
        total_delta = total - previous[1]
        if total_delta <= 0:
            return None
        return round(100 * (1 - idle_delta / total_delta))

    def disk_percent(self):
        try:
            usage = shutil.disk_usage("/")
        except OSError:
            return "—"
        if usage.total <= 0:
            return "—"
        return f"{round(100 * usage.used / usage.total)}%"

    def refresh_task_block(self):
        task = self.current_task()
        self.task_block.setVisible(self.shape == "expanded" and task is not None)
        if task is None:
            return
        self.task_name.setText(str(task.get("label", "")))
        progress = task.get("progress")
        self.task_percent.setText(f"{round(float(progress) * 100)}%" if progress is not None else "…")
        if progress is None:
            self.task_bar.setRange(0, 0)
        else:
            self.task_bar.setRange(0, 100)
            self.task_bar.setValue(round(float(progress) * 100))
        total = task.get("total")
        if total and progress is not None:
            done = float(progress) * float(total)
            self.task_detail.setText(f"{human_size(done)} of {human_size(total)}")
        else:
            self.task_detail.setText(str(task.get("detail", "")))

    def refresh_status(self):
        if self.system_label.isHidden():
            return
        self.system_label.setText(label(self.status_provider(), self.language))

    def tick(self):
        self.clock.setText(clock_text(QDateTime.currentDateTime(), self.language))
        self.activity.advance(self.current_task() is not None)
        if self.shape == "expanded":
            self.refresh_stats()
            self.refresh_task_block()
        task = self.current_task()
        self.percent.setText(f"{round(float(task['progress']) * 100)}%"
                             if task and task.get("progress") is not None else "")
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
        self.hunger.setTextVisible(False)
        self.feed_button.setText(text("feed_snack"))
        self.refill_button.setText(text("refill_bowl"))
        for key, string_key in (("Workspace", "workspace"), ("Mascot", "mascot"),
                                ("Files", "files"), ("Design", "design")):
            if key in self.shortcut_buttons:
                self.shortcut_buttons[key].setText(text(string_key))
        self.subtitle.setText(text("island_subtitle"))
        self.clock.hide()
        # The button names the language it is in, not the one it would switch
        # to: an Arabic interface should not carry an English word on it.
        self.language_button.setText(text("language_name"))
        self.language_button.setAccessibleName(text("language"))
        self.language_button.setToolTip(text("language"))
        for key, cell in self.stat_cells.items():
            cell.title.setText(text("stat_" + key))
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
