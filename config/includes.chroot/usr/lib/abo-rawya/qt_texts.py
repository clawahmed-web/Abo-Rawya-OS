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

from PyQt6.QtCore import QLibraryInfo, QTranslator
from PyQt6.QtWidgets import QApplication

from localization import load_language as _load_language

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
