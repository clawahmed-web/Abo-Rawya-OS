"""Qt's own words: standard buttons, file dialogs and the text-field menu.

A lot of what a person reads in this program is drawn by Qt, not written here: the
OK/Cancel/Yes/No of every `QMessageBox` and `QDialogButtonBox`, every word in a
`QFileDialog` (its column titles, its buttons, its shortcuts), and the copy/paste menu
of every text field. Those follow a `QTranslator` installed on the application. With
none installed they are English inside an Arabic window, however good the program's own
words are, and fixing them one dialog at a time only moves the problem along.

Qt ships those translations as `.qm` files. This module finds the ones that belong to
the interface language, installs the Arabic set when the window is Arabic, and takes it
out again when the language changes, so a live switch does not leave half the screen in
the old language. A build that ships no translations changes nothing and says so.
"""
import os

from PyQt6.QtCore import QLibraryInfo, Qt, QTranslator
from PyQt6.QtWidgets import (QApplication, QComboBox, QFileDialog, QFileIconProvider,
                             QLabel, QSplitter, QTreeView)

from localization import bridge as _bridge, is_rtl as _is_rtl, load_language as _load_language

# Qt's translations for one language arrive as several files: the widgets themselves
# (qtbase), the help viewer, and a few module-specific ones. qtbase is the one that
# carries the standard buttons and the file dialog, so it is the one that must be found.
_REQUIRED = ("qtbase_{}", "qt_{}")
_OPTIONAL = ("qt_help_{}",)

_installed = []


def search_dirs():
    """Every place a Qt install in this program could keep its translations."""
    dirs = [QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)]
    here = os.path.dirname(os.path.abspath(__file__))
    # The wheel puts them beside the Qt libraries; a distribution puts them under /usr.
    dirs += [
        os.path.join(here, "translations"),
        os.path.join(os.path.dirname(here), "translations"),
        "/usr/share/qt6/translations",
        "/usr/share/qt5/translations",
    ]
    seen, out = set(), []
    for directory in dirs:
        if directory and directory not in seen and os.path.isdir(directory):
            seen.add(directory)
            out.append(directory)
    return out


def available(language):
    """The translation files that exist for this language, required ones first."""
    found = []
    for pattern in _REQUIRED + _OPTIONAL:
        name = pattern.format(language) + ".qm"
        for directory in search_dirs():
            path = os.path.join(directory, name)
            if os.path.isfile(path):
                found.append(path)
                break
    return found


def _clear(app):
    while _installed:
        app.removeTranslator(_installed.pop())


# Qt writes the date column of its file model through the *system* locale, and with no
# time locale set that is `d MM yyyy` - four numbers in a row, not a date. The value is
# read once, when the application object is built, so this has to run before it.
DATE_LOCALE = "en_GB.UTF-8"


def ensure_date_locale():
    """Give Qt a time locale so its file model writes `29/12/2026 13:33`.

    A value already in the environment wins: the machine may have been set up for a
    place on purpose, and this is a file dialog, not the place to overrule that.
    """
    if not os.environ.get("LC_TIME"):
        os.environ["LC_TIME"] = DATE_LOCALE
    return os.environ.get("LC_TIME")


def install(app, language=None):
    """Install Qt's own words for this language. True when the standard set loaded.

    Called once at start and again whenever the interface language changes; calling it
    with the same language twice is safe because the old translators are removed first.
    """
    language = language or _load_language()
    _clear(app)
    if language != "ar":
        return True  # English is what Qt draws when nothing is installed
    loaded = False
    for path in available(language):
        translator = QTranslator(app)
        if not translator.load(path):
            continue
        app.installTranslator(translator)
        _installed.append(translator)
        if os.path.basename(path).startswith("qtbase_"):
            loaded = True
    return loaded


def installed():
    """The translation files currently on the application, for a test or a report."""
    return [t.filePath() for t in _installed]


def attach(app=None):
    """Install for the language the program is set to, on the running application."""
    return install(app or QApplication.instance(), None)


class _Words(QFileIconProvider):
    """The type column, in the interface language.

    Qt fills that column from the icon provider, and its own Arabic translation has no
    words for `Folder`, `File` or `Drive` at all - the strings are the same in every
    language. The dialog lets us hand it another provider, which is the only seam Qt
    gives for this column.
    """

    def __init__(self, language):
        super().__init__()  # QFileIconProvider takes no parent; the dialog holds it
        self.language = language

    def type(self, info):
        word = super().type(info)
        return _bridge(word, self.language)


class _Dialog(QFileDialog):
    """A file dialog that is laid out the way this program reads.

    The tuning has to happen after the dialog is shown: Qt builds its tree and its
    sidebar during `show()`, so anything set before that is thrown away.
    """

    def __init__(self, parent, caption, language, mode):
        super().__init__(parent, caption)
        self._language = language
        self._mode = mode
        # The words for the type column are set before the folder is read: the model
        # asks the provider once per row, and a row it has already typed keeps that word.
        for view in self.findChildren(QTreeView):
            model = view.model()
            if model is not None and hasattr(model, "setIconProvider"):
                provider = _Words(language)
                self._icon_words = provider
                model.setIconProvider(provider)

    def showEvent(self, event):
        super().showEvent(event)
        _tune(self, self._language)


def _tune(dialog, language):
    for view in dialog.findChildren(QTreeView):
        model = view.model()
        if model is None or not hasattr(model, "setIconProvider"):
            continue
        # The model takes the provider, so the dialog keeps the only other reference:
        # a Python object that is collected while the model still holds it is a crash.
        provider = _Words(language)
        dialog._icon_words = provider
        model.setIconProvider(provider)
        # Rows already on screen were typed by the old provider, so the folder is read
        # again; without this the first rows keep an empty type cell.
        root = model.rootPath()
        model.setRootPath("")
        model.setRootPath(root)
        header = view.header()
        header.setStretchLastSection(False)
        for column in range(model.columnCount()):
            header.setSectionResizeMode(column, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, header.ResizeMode.Stretch)
        # A date cut to «13:33…» is not a date. The column is given room for the whole
        # value instead of being squeezed into what is left.
        view.resizeColumnToContents(3)
        if view.columnWidth(3) < 140:
            view.setColumnWidth(3, 140)
    for splitter in dialog.findChildren(QSplitter):
        sizes = splitter.sizes()
        if len(sizes) == 2 and sizes[0] < 150:
            splitter.setSizes([150, max(sizes[1], 200)])
    # Two of Qt's own Arabic words read like a dictionary here: «الأدّلة» for a folder
    # list, «اعثر في:» for the field a person is standing in.
    for label in dialog.findChildren(QLabel):
        word = label.text()
        if word in _QT_WORDS:
            label.setText(_bridge(_QT_WORDS[word], language))
    # The filter box carries Qt's own word for what it is filtering ("Directories" in a
    # folder dialog), and it is an item of a combo box, not a label.
    for combo in dialog.findChildren(QComboBox):
        for index in range(combo.count()):
            word = combo.itemText(index)
            if word in _QT_WORDS:
                combo.setItemText(index, _bridge(_QT_WORDS[word], language))


_QT_WORDS = {
    "الأدّلة": "Directories",
    "الأدلة": "Directories",
    "الأدّلة:": "Directories:",
    "الأدلة:": "Directories:",
    "اعثر في:": "Look in:",
    "المجلّدات:": "Directories:",
}


def file_dialog(parent, caption, start=None, *, mode="folder", language=None):
    """A file dialog whose two loose labels are in the interface language.

    Qt's Arabic covers the file dialog's columns and buttons, but it draws two of its
    labels («Look in:» and «Files of type:») from a path the translator does not reach,
    so they stay English in an Arabic window. They are set here by hand, on a dialog the
    caller then shows, which is also why the static `getExistingDirectory` cannot be used.
    """
    language = language or _load_language()
    dialog = _Dialog(parent, _bridge(caption, language), language, mode)
    if start:
        dialog.setDirectory(start)
    if mode == "folder":
        dialog.setFileMode(QFileDialog.FileMode.Directory)
        dialog.setOption(QFileDialog.Option.ShowDirsOnly, True)
    elif mode == "save":
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
    # Qt's own dialog, always: a native one ignores the labels set below, and the owner
    # would then meet an English dialog in an Arabic program.
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
    dialog.setLabelText(QFileDialog.DialogLabel.LookIn, _bridge("Look in:", language))
    dialog.setLabelText(QFileDialog.DialogLabel.FileType, _bridge("Files of type:", language))
    dialog.setLabelText(QFileDialog.DialogLabel.FileName, _bridge("File name:", language))
    dialog.setLayoutDirection(Qt.LayoutDirection.RightToLeft if _is_rtl(language)
                              else Qt.LayoutDirection.LeftToRight)
    _wear_the_theme(dialog)
    return dialog


# The theme's sheet covers the combo box's drop-down, so a filter box reads as a closed
# rectangle and nobody knows it opens. One arrow, drawn from the theme's own colours.
_COMBO_ARROW = """
QComboBox::drop-down {{
  subcontrol-origin: padding; subcontrol-position: center right;
  border: 0; width: 22px;
}}
QComboBox::down-arrow {{
  image: url({arrow}); width: 10px; height: 7px;
}}
QComboBox {{ padding-right: 26px; background: {background}; }}
"""

_ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")


def _arrow(text):
    """The drop-down arrow for this theme: a light one on a dark sheet, and the reverse.

    A stylesheet cannot recolour an image, so there are two files and the theme's own
    text colour decides which one is used.
    """
    try:
        colour = text.lstrip("#")
        red, green, blue = (int(colour[i:i + 2], 16) for i in (0, 2, 4))
        bright = (red * 299 + green * 587 + blue * 114) / 1000 > 128
    except (ValueError, IndexError):
        bright = True
    name = "combo-arrow-on-dark.svg" if bright else "combo-arrow-on-light.svg"
    return os.path.join(_ICONS, name).replace("\\", "/")


def _is_light(colour):
    """Whether a hex colour is a light one. The sheet's glass rules assume a dark window."""
    try:
        text = colour.lstrip("#")
        red, green, blue = (int(text[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, IndexError, AttributeError):
        return False
    return (red * 299 + green * 587 + blue * 114) / 1000 > 140


# `app_chrome.glass_qss` is written for a dark window: it paints the words of a combo box,
# a field and a label white. On a light theme that is white on cream - the filter box reads
# as an empty rectangle with an arrow. These rules go on after it, and only for a light
# sheet, so the dark dialog that was already accepted does not change at all.
_ON_A_LIGHT_SHEET = """
QComboBox, QSpinBox, QLineEdit {{ color: {text}; background: {surface}; }}
QLabel {{ color: {text}; }}
QPushButton {{ color: {text}; }}
QTreeView, QListView {{ color: {text}; background: {surface}; }}
QHeaderView::section {{ color: {text}; background: {accent}; }}
QComboBox QAbstractItemView {{ color: {text}; background: {surface};
  selection-background-color: {accent}; selection-color: {text}; }}
QScrollBar:vertical, QScrollBar:horizontal {{ background: {surface}; }}
"""


def _wear_the_theme(dialog):
    """Paint the dialog like the window that opened it.

    A file dialog is a top-level window, so it does not pick up the sheet a page sets on
    itself; without this it is the only white window in a dark program. The theme is read
    from the same preference the hub reads, and a failure here must never stop a dialog
    from opening - a light dialog is a worse look, not a broken program.
    """
    try:
        import app_chrome
        import preferences
        import themes

        theme = themes.get_theme(preferences.load().get("theme", "aurora"))
        sheet = theme.stylesheet() + app_chrome.glass_qss(theme) + _COMBO_ARROW.format(
            arrow=_arrow(theme.text), background=theme.background)
        if _is_light(theme.background):
            sheet += _ON_A_LIGHT_SHEET.format(
                text=theme.text, surface=theme.surface, accent=theme.accent, hover=theme.hover)
        dialog.setStyleSheet(sheet)
    except Exception:  # a theme that will not load is not a reason to fail a choice
        return


def open_folder(parent, caption, start=None, *, language=None):
    """Choose one folder. Returns "" when the reader closes the dialog without one."""
    dialog = file_dialog(parent, caption, start, mode="folder", language=language)
    if dialog.exec() != QFileDialog.DialogCode.Accepted:
        return ""
    chosen = dialog.selectedFiles()
    return chosen[0] if chosen else ""


def open_file(parent, caption, start=None, filters="", *, language=None):
    """Choose one existing file. Returns "" when the reader closes without one."""
    dialog = file_dialog(parent, caption, start, mode="file", language=language)
    if filters:
        dialog.setNameFilter(filters)
    if dialog.exec() != QFileDialog.DialogCode.Accepted:
        return ""
    chosen = dialog.selectedFiles()
    return chosen[0] if chosen else ""


def save_file(parent, caption, start=None, filters="", *, language=None):
    """Choose where to write one file. Returns "" when the reader closes without one."""
    dialog = file_dialog(parent, caption, start, mode="save", language=language)
    if filters:
        dialog.setNameFilter(filters)
    if dialog.exec() != QFileDialog.DialogCode.Accepted:
        return ""
    chosen = dialog.selectedFiles()
    return chosen[0] if chosen else ""
