"""Native desktop hub; KDE remains the session compositor."""
import a11y
import sys
import time
import navlog
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox, QLineEdit, QScrollArea, QDialog, QListWidget, QListWidgetItem, QDialogButtonBox, QFileDialog, QMessageBox
from PyQt6.QtCore import QProcess,Qt
from PyQt6.QtGui import QIcon
from themes import PRESETS,AURORA
from theme_store import all_themes,read_theme,install_theme,write_theme
from preferences import load,save
from file_manager import launch_plan as file_manager_plan
from file_manager_setup import FileManagerSetup
from favorites import validate_favorites
from localization import apply_font,translate,app_name,load_language,save_language,apply_direction,is_rtl

ROOT = Path(__file__).resolve().parent
APPS = {
    "Files": ("dolphin", ()),
    "Browser": ("firefox-esr", ()),
    "System Settings": ("systemsettings", ()),
    "Top Bubble": (sys.executable, (str(ROOT / "bubble.py"),)),
    "Abshdy Mascot": (sys.executable, (str(ROOT / "mascot.py"),)),
    "Mascot Studio": (sys.executable, (str(ROOT / "mascot_studio.py"),)),
    "Mascot Playground": (sys.executable, (str(ROOT / "playground.py"),)),
    "Document Reader": (sys.executable, (str(ROOT / "reader_window.py"),)),
    "Reversible Trash": (sys.executable, (str(ROOT / "trash_window.py"),)),
    "Developer Studio": (sys.executable, (str(ROOT / "developer_studio.py"),)),
    "Behavior Studio": (sys.executable, (str(ROOT / "behavior_studio.py"),)),
    "Theme Editor": (sys.executable, (str(ROOT / "theme_editor.py"),)),
    "Design Studio": (sys.executable, (str(ROOT / "settings.py"),)),
    "Windows Bridge": (sys.executable, (str(ROOT / "windows_bridge.py"),)),
    "Android Manager": (sys.executable, (str(ROOT / "android_manager.py"),)),
    "Universal Runtime": (sys.executable, (str(ROOT / "runtime_window.py"),)),
}

FOCUS_RING=("QPushButton:focus{border:2px solid %s;outline:none;}"
            " QLineEdit:focus,QComboBox:focus{border:2px solid %s;}"
            " QPushButton:focus QLabel{font-weight:600;}")


class Hub(QWidget):
    def __init__(self, launcher=None):
        super().__init__()
        self.launcher = launcher or QProcess.startDetached
        self.language = load_language()
        self.setWindowTitle("Abo Rawya — Workspace")
        self.resize(760, 510)
        self.theme=AURORA
        self.previous_theme=None
        layout = QVBoxLayout(self)
        title = QLabel("Abo Rawya OS")
        title.setStyleSheet("font-size:32px;font-weight:bold;")
        layout.addWidget(title)
        self.subtitle=QLabel("Your personal workspace");layout.addWidget(self.subtitle)
        self.search=QLineEdit();self.search.setPlaceholderText("Find an app…");layout.addWidget(self.search)
        self.theme_choice=QComboBox();self.theme_choice.setAccessibleName("Theme")
        self.themes=all_themes()
        for theme in self.themes.values():self.theme_choice.addItem(theme.name,theme.id)
        self.undo_button=QPushButton("Undo theme change");self.undo_button.setEnabled(False);self.undo_button.clicked.connect(self.undo_theme)
        import_button=self.import_button=QPushButton("Import theme JSON");import_button.clicked.connect(self.import_dialog)
        export_button=self.export_button=QPushButton("Export current theme");export_button.clicked.connect(self.export_dialog)
        self.language_button=QPushButton();self.language_button.setAccessibleName("Switch interface language");self.language_button.clicked.connect(self.toggle_language)
        controls=QHBoxLayout()
        self.theme_choice.setMaximumWidth(150);controls.addWidget(self.theme_choice);controls.addStretch(1)
        for button in (self.undo_button,self.import_button,self.export_button,self.language_button):
            controls.addWidget(button)
        layout.addLayout(controls)
        grid = self.grid = QGridLayout()
        self.buttons = {}
        for index, (label, (program, arguments)) in enumerate(APPS.items()):
            button = QPushButton(label)
            button.setAccessibleName(label)
            button.clicked.connect(lambda _checked=False, name=label, exe=program, args=arguments: self.launch(name, exe, args))
            self.buttons[label] = button
            grid.addWidget(button, index // 3, index % 3)
        from PyQt6.QtGui import QKeySequence,QShortcut
        find=QShortcut(QKeySequence.StandardKey.Find,self);find.activated.connect(self.focus_search)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setMinimumHeight(180)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollBar:vertical{width:10px;background:transparent;margin:0;} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;border:0;}")
        layout.addWidget(self.scroll,1)
        self.app_surface=QWidget();self.scroll.setWidget(self.app_surface)
        surface=QVBoxLayout(self.app_surface);surface.addLayout(grid);surface.addStretch()
        self.dock_label=QLabel("Dock");self.dock_label.setStyleSheet("font-weight:600;")
        layout.addWidget(self.dock_label)
        self.dock_area=QHBoxLayout()
        self.dock_left=QVBoxLayout();self.dock_right=QVBoxLayout()
        self.dock_area.addLayout(self.dock_left);self.dock_area.addStretch(1);self.dock_area.addLayout(self.dock_right)
        layout.addLayout(self.dock_area)
        self.dock_bottom=QHBoxLayout();layout.addLayout(self.dock_bottom)
        self.dock_buttons={}
        self.set_favorites(load()["favorites"],persist=False)
        edit=self.edit_button=QPushButton("Edit dock favorites");edit.clicked.connect(self.edit_favorites);controls.addWidget(edit)
        self.status = QLabel("Ready")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        layout.addStretch()
        self.theme_choice.setCurrentIndex(max(0,self.theme_choice.findData(load()["theme"])))
        self.apply_theme(self.themes[self.theme_choice.currentData()])
        self.theme_choice.currentIndexChanged.connect(self.select_theme)
        self.search.textChanged.connect(self.filter_apps)
        self.retranslate()
        a11y.label_controls(self)

    def retranslate(self):
        t=lambda key:translate(key,self.language)
        self.setWindowTitle(t("hub_window"))
        self.subtitle.setText(t("hub_subtitle"))
        self.search.setPlaceholderText(t("hub_search"))
        self.undo_button.setText(t("hub_undo"))
        self.import_button.setText(t("hub_import"))
        self.export_button.setText(t("hub_export"))
        self.edit_button.setText(t("hub_edit_dock"))
        self.dock_label.setText(t("hub_dock"))
        for name,button in self.buttons.items():button.setText(app_name(name,self.language))
        for name,button in getattr(self,"dock_buttons",{}).items():button.setText(app_name(name,self.language))
        self.language_button.setText("English" if is_rtl(self.language) else "العربية")
        self.language_button.setToolTip(t("language"))
        if not self.search.text().strip():self.status.setText(t("hub_ready"))
        apply_font(self,self.language)
        apply_direction(self,self.language)
    def toggle_language(self):
        try:save_language("en" if is_rtl(self.language) else "ar")
        except (OSError,ValueError):return False
        self.language=load_language();self.retranslate();self.filter_apps(self.search.text());return True
    def set_favorites(self,names,persist=True):
        selected=validate_favorites(names,APPS)
        for b in self.dock_buttons.values():
            for d in (self.dock_left,self.dock_right,self.dock_bottom):d.removeWidget(b)
            b.hide();b.deleteLater()
        self.dock_buttons={}
        target={"left":self.dock_left,"right":self.dock_right,"bottom":self.dock_bottom}[self.theme.dock]
        for label in selected:
            program,args=APPS[label];b=QPushButton(label);b.clicked.connect(lambda _=False,n=label,e=program,a=args:self.launch(n,e,a))
            b.setText(app_name(label,self.language));self.dock_buttons[label]=b;target.addWidget(b)
        if persist:
            p=load();p["favorites"]=selected;save(p)
    def edit_favorites(self):
        dialog=QDialog(self);dialog.setWindowTitle(translate("hub_favorites_title",self.language));apply_direction(dialog,self.language)
        layout=QVBoxLayout(dialog);items=QListWidget();layout.addWidget(items)
        for name in APPS:
            item=QListWidgetItem(app_name(name,self.language));item.setData(Qt.ItemDataRole.UserRole,name);item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if name in self.dock_buttons else Qt.CheckState.Unchecked);items.addItem(item)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);layout.addWidget(buttons)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject)
        if dialog.exec()==QDialog.DialogCode.Accepted:self.set_favorites([items.item(i).data(Qt.ItemDataRole.UserRole) or items.item(i).text() for i in range(items.count()) if items.item(i).checkState()==Qt.CheckState.Checked])
    def filter_apps(self,text):
        query=text.strip().casefold()
        def matches(name):
            return query in name.casefold() or query in app_name(name,self.language).casefold()
        for name,button in self.buttons.items():button.setVisible(matches(name))
        count=sum(matches(n) for n in self.buttons)
        self.status.setText(translate("hub_ready",self.language) if not query else translate("hub_matching",self.language).format(count=count))
    def select_theme(self,*_):
        theme=self.themes[self.theme_choice.currentData()]
        if theme.id!=self.theme.id:self.previous_theme=self.theme
        self.apply_theme(theme);prefs=load();prefs["theme"]=theme.id;save(prefs)
        self.undo_button.setEnabled(self.previous_theme is not None)
    def undo_theme(self):
        if self.previous_theme is None:return False
        target=self.previous_theme;self.previous_theme=None
        self.theme_choice.blockSignals(True)
        try:self.theme_choice.setCurrentIndex(self.theme_choice.findData(target.id))
        finally:self.theme_choice.blockSignals(False)
        self.apply_theme(target);p=load();p["theme"]=target.id;save(p)
        self.undo_button.setEnabled(False);return True
    def import_theme(self,path):
        theme=read_theme(path);install_theme(theme)
        self.themes[theme.id]=theme
        i=self.theme_choice.findData(theme.id)
        if i<0:self.theme_choice.addItem(theme.name,theme.id);i=self.theme_choice.findData(theme.id)
        else:self.theme_choice.setItemText(i,theme.name)
        self.theme_choice.setCurrentIndex(i);self.select_theme()
        return theme
    def import_dialog(self):
        path = qt_texts.open_file(self,"Import theme","","JSON (*.json)")
        if path:
            try:self.import_theme(path)
            except (OSError,ValueError) as e:QMessageBox.warning(self,"Theme rejected",str(e))
    def export_dialog(self):
        path = qt_texts.save_file(self,"Export theme",self.theme.id+".json","JSON (*.json)")
        if path:
            try:write_theme(path,self.theme)
            except (OSError,ValueError) as e:QMessageBox.warning(self,"Export failed",str(e))
    def apply_theme(self,theme):
        self.theme=theme
        self.setStyleSheet(theme.stylesheet()+(FOCUS_RING % (theme.text,theme.text)))
        cols={"grid":3,"list":1,"compact":4}[theme.layout]
        for index,button in enumerate(self.buttons.values()):
            self.grid.removeWidget(button);self.grid.addWidget(button,index//cols,index%cols)
        self.grid.setSpacing(5 if theme.layout=="compact" else 10)
        docks={"left":self.dock_left,"right":self.dock_right,"bottom":self.dock_bottom}
        for b in self.dock_buttons.values():
            for d in docks.values():d.removeWidget(b)
            docks[theme.dock].addWidget(b)
        self.app_surface.adjustSize()

    def focus_tiles(self):
        return [b for b in self.buttons.values() if b.isVisible() and b.isEnabled()]

    def move_tile_focus(self, step):
        """Move focus between app tiles with the arrow keys."""
        tiles = self.focus_tiles()
        if not tiles:
            return False
        current = self.focusWidget()
        if current not in tiles:
            tiles[0].setFocus(Qt.FocusReason.TabFocusReason)
            return True
        index = tiles.index(current) + step
        if 0 <= index < len(tiles):
            tiles[index].setFocus(Qt.FocusReason.TabFocusReason)
            self.scroll.ensureWidgetVisible(tiles[index])
        return True

    def keyPressEvent(self, event):
        key = event.key()
        columns = {"grid": 3, "list": 1, "compact": 4}.get(self.theme.layout, 3)
        if key in (Qt.Key.Key_Right, Qt.Key.Key_Down) and self.move_tile_focus(1 if key == Qt.Key.Key_Right else columns):
            return
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Up) and self.move_tile_focus(-1 if key == Qt.Key.Key_Left else -columns):
            return
        if key == Qt.Key.Key_Escape and self.search.text():
            self.search.clear()
            self.filter_apps("")
            return
        super().keyPressEvent(event)

    def focus_search(self):
        self.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self.search.selectAll()
        return True

    def launch(self, label, program, arguments=()):
        try:
            if label=='Files':program,arguments=file_manager_plan(load()['file_manager'])
            started=time.monotonic()
            ok, _pid = self.launcher(program, list(arguments))
            navlog.record("hub launch "+label, (time.monotonic()-started)*1000)
        except (OSError, RuntimeError, ValueError) as error:
            self.status.setText(f"Could not open {label}: {error}")
            return False
        self.status.setText("Opened " + label if ok else "Application unavailable: " + label)
        return bool(ok)

def window_factory():
    """Which window the app opens.

    Imported inside the call on purpose: `hub_shell` reads `APPS` from this
    module, so a top-level import would run while this module is still loading.
    """
    import hub_shell
    return hub_shell.Shell


def build_window():
    """The window the app starts with: the shell owns the frame since P442."""
    return window_factory()()


def open_hub():
    """The hub itself: the window the rest of the session lives in."""
    window = build_window()
    window.show()
    navlog.since_start("hub")
    if not load()['file_manager_setup_done']:
        FileManagerSetup(window).exec()
    return window


def ask_first_boot(app):
    """Show the setup questions first, and open the hub once they are answered."""
    import first_boot_gate
    import first_boot_window
    setup = first_boot_gate.start()
    shown = {}

    def finished():
        result = first_boot_gate.finish(setup)
        if not result["complete"]:
            return None            # the page says which questions are still owed
        shown["window"].close()
        shown["hub"] = open_hub()
        return None

    window = first_boot_window.build(setup, theme=AURORA, language=load_language(),
                                     on_finish=finished)
    shown["window"] = window
    window.resize(1100, 760)
    window.show()
    return app


def main():
    # The date column of the file dialog is written through Qt's system locale, which is
    # read when the application object is built, so it is settled first.
    import qt_texts
    qt_texts.ensure_date_locale()
    app = QApplication(sys.argv)
    # Qt's own words (standard buttons, file dialogs, the text-field menu) follow a
    # translator, not the program's language; install it before the first window.
    qt_texts.install(app)
    app.setWindowIcon(QIcon("/usr/share/pixmaps/abo-rawya.svg"))
    import first_boot_gate
    if first_boot_gate.needs_setup():
        ask_first_boot(app)
    else:
        open_hub()
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
