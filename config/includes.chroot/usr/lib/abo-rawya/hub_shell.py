"""The hub window with the chrome, the cards and the palette, put together.

Nothing new is decided here: the cards come from `home_cards`, the palette from
`command_palette`, the confirmation rule from `shell_actions`, and the numbers
from the modules that own them. This file only places them.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QKeySequence, QPainter, QShortcut
from PyQt6.QtWidgets import QScrollArea, QWidget

import app_chrome as chrome
import app_chrome_ui as chrome_ui
import glass_budget
import glass_surface
import command_palette as palette
import command_palette_ui as palette_ui
import home_cards
import shell_actions
import task_bar_ui
import themes

try:  # the hub owns the app list; if it cannot be read, the palette still works
    import hub
    HUB_APPS = dict(getattr(hub, "APPS", {}))
except Exception:  # pragma: no cover - only when the hub cannot load here
    HUB_APPS = {}

# The pages' names in both languages: the interface opens in English and Arabic is a
# choice, so a page carries its two names and the shell picks by the language in use.
PAGES = (
    ("page:programs", ("Programs", "البرامج"), ("programs", "packages", "apps")),
    ("page:hardware", ("Hardware", "العتاد والتعريفات"), ("hardware", "drivers", "pci")),
    ("page:settings", ("Settings", "الإعدادات"), ("settings", "preferences")),
    ("page:health", ("System health", "صحة النظام"), ("health",)),
    ("page:log", ("Activity log", "سجل التشغيل"), ("log", "navlog")),
    ("page:backup", ("Backups", "النسخ الاحتياطي"), ("backup",)),
    ("page:update", ("System update", "تحديث النظام"), ("update", "upgrade")),
)


def _named(pages, language):
    """The pages with the name for the language in use."""
    return tuple((page_id, names[1] if language == "ar" else names[0], aliases)
                 for page_id, names, aliases in pages)


def current_language():
    """The language the interface is in, from the one place that decides it."""
    import localization
    return localization.load_language()
COMMANDS = (
    ("cmd:refresh", "تحديث الكروت", ("refresh",), False),
    ("cmd:disk-format", "تنسيق القرص", ("format", "disk"), True),
)


# The home page's words, in both languages: the window picks one, and a card is
# not allowed to answer in the other.
CARD_WORDS = {
    "en": {
        # Short enough to fit a card at its narrowest: a button that clips its own
        # words is worse than a button that says less.
        "status": ("System status", "System health"),
        "program": ("Program", "Program centre"),
        "updates": ("Updates", "Check updates"),
        "trash": ("Trash", "Open trash"),
        "memory": "Memory {}%",
        "uptime": "Up {} h {} m",
        "battery": "Battery {}%",
    },
    "ar": {
        "status": ("حالة النظام", "افتح صحة النظام"),
        "program": ("البرنامج", "افتح مركز البرامج"),
        "updates": ("التحديثات", "راجع التحديثات"),
        "trash": ("السلة", "افتح السلة"),
        "memory": "ذاكرة {}٪",
        "uptime": "تشغيل {} س {} د",
        "battery": "بطارية {}٪",
    },
}


def _words(language=None):
    language = language or current_language()
    return CARD_WORDS.get(language, CARD_WORDS["en"])


def _status_line(language=None):
    """The one status module that can answer here, in one honest line."""
    import system_status
    said = _words(language)
    status = system_status.read_status()
    parts = []
    if status.memory_percent is not None:
        parts.append(said["memory"].format(status.memory_percent))
    if status.uptime_seconds is not None:
        hours = status.uptime_seconds // 3600
        minutes = (status.uptime_seconds % 3600) // 60
        parts.append(said["uptime"].format(hours, minutes))
    if status.battery_percent is not None:
        parts.append(said["battery"].format(status.battery_percent))
    return " · ".join(parts) if parts else None


def _program_line():
    """One program card from the module that owns the per-field source rule."""
    import program_status
    answer = program_status.card({"state": "installed", "package": "abo-rawya"})
    return program_status.describe_card(answer)


def cards(language=None):
    said = _words(language)
    return (
        home_cards.Card("status", said["status"][0], "system_status", said["status"][1], order=1),
        home_cards.Card("programs", said["program"][0], "program_status", said["program"][1], order=2),
        home_cards.Card("updates", said["updates"][0], "self_update_verify", said["updates"][1], order=3),
        home_cards.Card("trash", said["trash"][0], "trash", said["trash"][1], dangerous=True, order=4),
    )


def readers(language=None):
    return {"system_status": lambda: _status_line(language),
            "program_status": _program_line}


def entries():
    return shell_actions.entries_for(HUB_APPS, _named(PAGES, current_language()), COMMANDS)


class _PageScroll(QScrollArea):
    """A scroll area that answers for the page inside it, the way the glass does.

    The window keeps asking the panel which page it is showing; scrolling must change
    how much of the page fits, not what the panel answers.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.handle = None

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # The handle is placed in the card's own coordinates, so it has to be told
        # when the card changes size.
        if self.handle is not None:
            self.handle.follow()

    def __getattr__(self, name):
        if name in ("widget", "viewport", "setWidget", "child"):
            raise AttributeError(name)
        widget = self.widget()
        if widget is None:
            raise AttributeError(name)
        return getattr(widget, name)


class _ScrollHandle(QWidget):
    """The page's scroll handle, drawn on the card instead of beside it.

    Qt's own scroll bar paints its slot from the palette, and the slot landed in the
    strip between the card's rounded edge and its content: a lighter band that read
    as a groove cut into the glass. The handle is drawn here instead, a few pixels
    in from the card's edge, and only while the page is taller than the window.
    """

    WIDTH = 10
    GAP = 6
    TOP = 16
    MIN_HEIGHT = 40

    def __init__(self, area):
        super().__init__(area)
        self.setObjectName("ScrollHandle")
        self.area = area
        # The page under the handle still takes the wheel and the clicks.
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.tint = QColor(255, 255, 255, 70)
        bar = area.verticalScrollBar()
        bar.rangeChanged.connect(self.follow)
        bar.valueChanged.connect(self.follow)
        self.follow()

    def paintEvent(self, event):
        """A rounded slab of light, drawn by hand: a widget style would fill the
        whole rectangle and square off the corners."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.tint)
        painter.drawRoundedRect(self.rect(), 3, 3)

    def span(self):
        bar = self.area.verticalScrollBar()
        return bar.maximum() - bar.minimum(), bar.value() - bar.minimum()

    def follow(self, *_):
        """Put the handle where the page's own scroll position says it belongs."""
        span, offset = self.span()
        self.setVisible(span > 0)
        if span <= 0:
            return
        track = max(1, self.area.height() - 2 * self.TOP)
        viewport = max(1, self.area.viewport().height())
        height = max(self.MIN_HEIGHT, int(round(track * viewport / float(viewport + span))))
        height = min(height, track)
        room = track - height
        top = self.TOP + int(round(room * offset / float(span)))
        mirrored = self.area.layoutDirection() == Qt.LayoutDirection.RightToLeft
        left = self.GAP if mirrored else max(0, self.area.width() - self.GAP - self.WIDTH)
        self.setGeometry(left, top, self.WIDTH, height)
        self.raise_()


class _Scrim(QWidget):
    """A dim layer under the palette, so the window behind it stays readable."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(*chrome.glass_color("scrim")))


class Shell(chrome_ui.ChromeWindow):
    """The window: chrome on top, cards in the body, the palette over them."""

    def __init__(self, parent=None):
        language = current_language()
        super().__init__("أبو راوي" if language == "ar" else "Abo Rawya",
                         "مركز البرامج" if language == "ar" else "Program Center", None, parent)
        # The shell brings its own look: the theme's colours, then the glass
        # alphas laid over them. Without this the window falls back to Qt's grey.
        theme = themes.AURORA
        self.setStyleSheet(theme.stylesheet() + chrome.glass_qss(theme))
        self._entries = entries()
        self.page = None
        self.panel = home_cards_ui_panel()
        self.body.addWidget(self.panel)
        self.bar = task_bar_ui.FloatingBar(self)
        self.bar.show()
        # The bar floats over the content by design, so the content keeps clear of
        # it: the last row of a page must be readable, not hidden behind the bar.
        self.body.setContentsMargins(18, 14, 18,
                                     task_bar_ui.BAR_HEIGHT + 2 * task_bar_ui.MARGIN)
        self.scrim = _Scrim(self)
        self.scrim.hide()
        self.palette_dialog = palette_ui.PaletteDialog(self._entries, self)
        self.palette_dialog.setWindowFlags(Qt.WindowType.Widget)
        self.palette_dialog.hide()
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self.open_palette)
        QShortcut(QKeySequence("Escape"), self, activated=self.close_palette)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # The bar may never be wider than the window: it is told the most room it
        # can have and trims its own capsules to fit, keeping the clock.
        self.bar.adjustSize()
        self.bar.set_room(self.width() - 40)
        self.bar.move((self.width() - self.bar.width()) // 2,
                      self.height() - self.bar.height() - task_bar_ui.MARGIN)
        self.bar.raise_()
        self.scrim.setGeometry(0, 0, self.width(), self.height())
        width = min(620, max(360, self.width() - 120))
        self.palette_dialog.setGeometry((self.width() - width) // 2, 70, width,
                                        min(420, max(260, self.height() - 180)))

    def open_palette(self, text=""):
        self.palette_dialog.field.setText(text)
        self.palette_dialog.refresh(text)
        self.scrim.show()
        self.scrim.raise_()
        self.palette_dialog.show()
        self.palette_dialog.raise_()
        self.palette_dialog.field.setFocus()

    def close_palette(self):
        self.palette_dialog.hide()
        self.scrim.hide()

    def choose(self, entry_id, confirmed=False):
        """The one path a choice takes: the rule lives in shell_actions."""
        return shell_actions.activate(self._entries, entry_id, confirmed=confirmed,
                                      executor=self._run)

    def _run(self, entry):
        if entry.id == "page:programs":
            self.show_programs()
            return "فتح: " + entry.label
        if entry.id == "page:hardware":
            self.show_hardware()
            return "فتح: " + entry.label
        if entry.id == "page:settings":
            self.show_settings()
            return "فتح: " + entry.label
        if entry.id == "page:health":
            self.show_health()
            return "فتح: " + entry.label
        if entry.id == "page:log":
            self.show_activity()
            return "فتح: " + entry.label
        if entry.id == "page:backup":
            self.show_backup()
            return "فتح: " + entry.label
        if entry.id == "page:update":
            self.show_update()
            return "فتح: " + entry.label
        if entry.id == "cmd:refresh":
            self.refresh()
            return "تم التحديث"
        if entry.id == "cmd:disk-format":
            return "مفيش قرص محدد، ومفيش كتابة"
        return "فتح: " + entry.label

    def _glassed(self, panel):
        """The page on real glass, in a scroll area: the frost is painted, the content
        stays crisp, and a page taller than the window scrolls instead of being cut.

        The window used to refuse to be shorter than the tallest page, and a page that
        outgrew the window lost its bottom - on a 600px screen the last rows simply
        were not there and there was nothing to scroll.
        """
        import glass_surface
        from PyQt6.QtWidgets import QScrollArea
        # The floating bar sits over the page, so the viewport keeps a strip clear at
        # the bottom: the last row must be readable, not hidden behind the bar.
        inset = task_bar_ui.BAR_HEIGHT + 2 * task_bar_ui.MARGIN
        if hasattr(panel, "setViewportMargins"):
            panel.setViewportMargins(0, 0, 0, inset)
        area = _PageScroll()
        area.setObjectName("PageScroll")
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setViewportMargins(0, 0, 0, inset)
        # The native bar is not shown: its slot is painted from the palette and lands
        # in the card's edge as a groove. `_ScrollHandle` draws the handle on the card.
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}"
            "QScrollArea > QWidget > QWidget{background:transparent;}")
        area.setWidget(panel)
        # The viewport must not paint its own slab behind the glass, or the page sits
        # on a dark rectangle that belongs to another program's palette.
        area.viewport().setAutoFillBackground(False)
        area.viewport().setStyleSheet("background:transparent;")
        area.setAutoFillBackground(False)
        area.handle = _ScrollHandle(area)
        # The glass is the outer surface and the scroll area lives inside it, so the
        # bar is drawn on the panel and not in the margin beside it.
        return glass_surface.GlassHost(area, wallpaper=self.wallpaper.picture)

    def refresh(self):
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        if self.page == "programs":
            self.panel = self._glassed(programs_page(themes.AURORA))
        elif self.page == "hardware":
            self.panel = self._glassed(hardware_page(themes.AURORA))
        else:
            self.panel = self._glassed(home_cards_ui_panel())
        self.body.addWidget(self.panel)

    def _name_page(self, page_id):
        """The window's title names the page it is showing."""
        names = dict((page, names) for page, names, _aliases in PAGES)
        pair = names.get(page_id)
        if pair is None:
            self.set_page("")
        else:
            self.set_page(pair[1] if current_language() == "ar" else pair[0])

    def show_programs(self):
        """The programs page: one honest row per program, drawn by its own module."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(programs_page(themes.AURORA))
        self.page = "programs"
        self._name_page("page:programs")
        self.body.addWidget(self.panel)
        return self.panel

    def show_hardware(self):
        """The hardware page: the panel `hardware_view` answers, drawn by its own module."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(hardware_page(themes.AURORA))
        self.page = "hardware"
        self._name_page("page:hardware")
        self.body.addWidget(self.panel)
        return self.panel

    def show_health(self):
        """The health page: the bar's own readings, sampled while the page is open."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(health_page(themes.AURORA))
        self.page = "health"
        self._name_page("page:health")
        self.body.addWidget(self.panel)
        return self.panel

    def show_activity(self):
        """The activity log: the real trail, read back from the module that owns it."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(activity_page(themes.AURORA))
        self.page = "log"
        self._name_page("page:log")
        self.body.addWidget(self.panel)
        return self.panel

    def show_backup(self):
        """The backups page: a real file on this machine, its size and its digest."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(backup_page(themes.AURORA))
        self.page = "backup"
        self._name_page("page:backup")
        self.body.addWidget(self.panel)
        return self.panel

    def show_update(self):
        """The update page: the folder the owner drops a package in, read as it is now."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(update_screen_page(themes.AURORA))
        self.page = "update"
        self._name_page("page:update")
        self.body.addWidget(self.panel)
        return self.panel

    def show_settings(self):
        """The settings page: real settings, saved through the module that owns them."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(settings_page(themes.AURORA, on_save=self._apply_settings))
        self.page = "settings"
        self._name_page("page:settings")
        self.body.addWidget(self.panel)
        return self.panel

    def _apply_settings(self, changed):
        """A saved setting changes the window now, or says it needs a restart."""
        if not isinstance(changed, dict):
            raise ValueError("changed settings come as a mapping")
        if "theme" in changed:
            theme = themes.get_theme(changed["theme"])
            self.setStyleSheet(theme.stylesheet() + chrome.glass_qss(theme))
        if "glass_quality" in changed:
            budget = glass_budget.budget(changed["glass_quality"])
            for host in self.findChildren(glass_surface.GlassHost):
                host.frost.budget = dict(budget)
                host.frost.dirty()
        if "max_fps" in changed:
            for host in self.findChildren(glass_surface.GlassHost):
                host.gate.set_rate(changed["max_fps"])
        self.update()
        return changed

    def show_cards(self):
        """Back to the cards; the hardware page is only a reading and can be left any time."""
        self.body.removeWidget(self.panel)
        self.panel.hide()
        self.panel.deleteLater()
        self.panel = self._glassed(home_cards_ui_panel())
        self.page = None
        self.set_page("")
        self.body.addWidget(self.panel)
        return self.panel


def home_cards_ui_panel():
    import home_cards_ui
    language = current_language()
    return home_cards_ui.CardsPanel(cards(language), readers(language), language=language)


def programs_page(theme=None):
    """The programs page for this machine, read fresh every time it is opened.

    The names are the packages this project already declares, and the states come
    from the machine: a program the machine cannot answer for says so instead of
    being counted as missing.
    """
    import programs_page as page
    import program_status
    # The page speaks the window's language: the window is the one that knows it.
    return page.build(program_status.reviewed_packages(), theme=theme,
                      language=current_language())


def backup_page(theme=None, language=None):
    """The backups page: the last backup read back, and the button that writes one."""
    import shutil
    import time
    from pathlib import Path

    import backup_ui
    import backup_view
    import restore_view
    language = language or current_language()
    page = backup_ui.build(backup_view.screen(language=language), theme=theme,
                           language=language)

    def archive_path():
        found = backup_view.latest()
        if not found or found["state"] != "ok":
            return None
        return Path(found["target"]) / found["name"]

    def refresh_restore():
        archive = archive_path()
        if archive is None:
            page.update_restore(None)
            return None
        try:
            return page.update_restore(restore_view.screen(archive,
                                                           backup_view.config_dir(),
                                                           language))
        except ValueError:
            page.update_restore(None)
            return None

    def make():
        made = backup_view.create()
        # The page shows the file that was just written, not the one before it.
        page.update_screen(backup_view.screen(language=language))
        refresh_restore()
        return made

    def write(path):
        """Put one file back from the archive it came from."""
        import tarfile
        archive = archive_path()
        with tarfile.open(archive, "r:gz") as bundle:
            member = bundle.getmember(path)
            target = backup_view.config_dir() / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.extractfile(member) as source, open(target, "wb") as handle:
                shutil.copyfileobj(source, handle)
        return str(target)

    def stash(path):
        """Move a file the backup does not know into a folder beside it. Nothing is deleted."""
        folder = backup_view.backup_dir().parent / "restore-stash" / time.strftime("%Y%m%d-%H%M%S")
        source = backup_view.config_dir() / path
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        return str(target)

    def run(plan, consent):
        return restore_view.run(plan, consent, write, stash, language)

    page.on_backup = make
    page.on_restore = run
    refresh_restore()
    return page


def update_folder():
    """Where the owner drops a package: one manifest, one snapshot, one folder of files."""
    import os
    from pathlib import Path
    base = os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")
    return Path(base) / "abo-rawya" / "update"


def update_request(word="", folder=None):
    """The page's request read off the disk, or None when nothing was dropped there."""
    import json
    import os
    import shutil
    from pathlib import Path
    base = Path(folder) if folder is not None else update_folder()
    manifest_file = base / "manifest.json"
    snapshot_file = base / "snapshot.json"
    if not manifest_file.is_file() or not snapshot_file.is_file():
        return None
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    snapshot = json.loads(snapshot_file.read_text(encoding="utf-8"))
    package = {}
    staged = base / "package"
    if staged.is_dir():
        for found in sorted(staged.rglob("*")):
            if found.is_file():
                package[str(found.relative_to(staged))] = found.read_bytes()
    free = shutil.disk_usage(base).free // (1024 * 1024)
    return {"current": (os.environ.get("ABO_RAWYA_VERSION") or "").strip(),
            "target": manifest.get("version"),
            "manifest": manifest.get("files"),
            "snapshot": snapshot,
            "free_mb": free,
            "needed_mb": manifest.get("needed_mb") or 0,
            "owner_word": word,
            "package": package,
            "root": manifest.get("root") or "/",
            "config_home": str(base.parent),
            "post_check": manifest.get("post_check")}


def update_screen_page(theme=None, language=None, folder=None):
    """The update page: the six steps, the verdict, and the run on the owner's word."""
    import update_page as page_module
    import update_ui
    language = language or current_language()
    state = {"page": None}

    def draw(word=""):
        request = update_request(word, folder)
        if request is None:
            answer = {"may_run": False, "blocked_by": None, "steps": [],
                      "line": "مفيش مانيفست في مجلد التحديث: {}.".format(update_folder()),
                      "from": "", "to": ""}
        else:
            try:
                answer = page_module.screen(request)
            except ValueError as error:
                answer = {"may_run": False, "blocked_by": None, "steps": [],
                          "line": "الطلب مش مقروء: {}".format(error), "from": "", "to": ""}
        answer["word_text"] = word
        state["page"] = answer
        return update_ui.build(answer, theme=theme, language=language,
                               on_word=draw, on_run=run)

    def run(word):
        request = update_request(word, folder)
        if request is None:
            return None
        answer = page_module.run(request)
        answer["word_text"] = word
        state["page"] = answer
        return answer

    page = draw()
    page.on_run = run
    page.redraw = draw
    return page


def activity_page(theme=None, language=None):
    """The activity log page: one read of the trail, newest first."""
    import activity_log
    import activity_ui
    language = language or current_language()
    return activity_ui.build(activity_log.screen(language=language), theme=theme,
                             language=language)


def health_page(theme=None, language=None):
    """The health page: one sampler, one history, refreshed while it is open."""
    import health_ui
    import health_view
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QScrollArea
    language = language or current_language()
    sampler = health_view.Sampler()
    history = health_view.History()
    # Two readings before the first paint: a CPU percentage needs two moments, and
    # a page that opens saying "unknown" for a second looks broken.
    history.add(sampler.read())
    sample = sampler.read()
    history.add(sample)
    page = health_ui.build(health_view.screen(sample, history, language, measuring=True),
                           theme=theme, language=language)
    timer = QTimer(page)
    timer.setInterval(2000)

    def refresh():
        reading = sampler.read()
        history.add(reading)
        page.update_screen(health_view.screen(reading, history, page.language))

    timer.timeout.connect(refresh)
    timer.start()
    # One extra reading a moment later: the first CPU percentage is ready then, so
    # the page stops saying "measuring" without waiting the full interval.
    QTimer.singleShot(1200, refresh)
    page.refresh_now = refresh
    area = QScrollArea()
    area.setObjectName("PageScroll")
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setStyleSheet("#PageScroll,#PageScroll > QWidget > QWidget{background:transparent;}")
    area.setWidget(page)
    area.page = page
    return area


def settings_page(theme=None, on_save=None, language=None):
    """The settings page, built from the module that owns the settings."""
    import settings_ui
    import settings_view
    from PyQt6.QtWidgets import QScrollArea
    language = language or current_language()
    page = settings_ui.build(settings_view.screen(language), on_save=on_save,
                             theme=theme, language=language)
    area = QScrollArea()
    area.setObjectName("PageScroll")
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setStyleSheet("#PageScroll,#PageScroll > QWidget > QWidget{background:transparent;}")
    area.setWidget(page)
    area.page = page
    return area


def hardware_page(theme=None):
    """The hardware panel for this machine, read fresh every time it is opened.

    A machine can report more devices than a window can hold, so the page scrolls
    rather than cutting the last devices off.
    """
    import hardware_panel_ui
    import hardware_view
    from PyQt6.QtWidgets import QScrollArea
    # The page speaks the window's language, like every other page.
    panel = hardware_panel_ui.build(hardware_view.screen(language=current_language()),
                                    theme=theme, language=current_language())
    area = QScrollArea()
    area.setObjectName("PageScroll")
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setStyleSheet("#PageScroll,#PageScroll > QWidget > QWidget{background:transparent;}")
    area.setWidget(panel)
    area.panel = panel
    return area
