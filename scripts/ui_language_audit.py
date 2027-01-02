"""Every user-visible line that is still English in an Arabic screen.

A screen that speaks Arabic with one English sentence in it reads as unfinished, and
the sentence is never where the author looked: it hides in a fallback, in a key the
Arabic side never got, or in a widget built straight from a literal.

This module reads the modules as text and reports three things, each with its file
and line:

* a key the English side has and the Arabic side does not, which is a sentence that
  falls back to English at run time;
* an Arabic sentence carrying a Latin word that is not a name - a path, a version, a
  product name or a file name is a name and stays as it is;
* a widget built from an English literal whose sentence `localization` has no Arabic
  for, which is a line that stays English in an Arabic window;
* a widget sentence in a module that never asks `localization` at all, which is a
  screen that never had a second language.

The translation table is the one `localize()` really uses, read from the source, so
this cannot disagree with what the window does at run time.

It imports nothing it reads and opens no window: it is a reading of the source.
"""
import ast
import re
from pathlib import Path

ARABIC = re.compile(r"[\u0600-\u06FF]")
LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9.+#_-]*[A-Za-z0-9+#]|[A-Za-z]")
PLACEHOLDER = re.compile(r"^(\{[a-z_]+\}|%[dsp]|%\d*\$?[dsp])$")

# Names, not words: these are product names, formats, standards and the owner's own
# hardware. They are not translated and their presence is not a defect.
TECHNICAL = {
    "BIOS", "UEFI", "KDE", "Qt", "PyQt6", "JSON", "YAML", "UTF-8", "SHA-256", "SHA256",
    "ISO", "USB", "SSD", "NVMe", "GPU", "CPU", "RAM", "VRAM", "API", "URL", "URI",
    "LTR", "RTL", "HTML", "CSS", "PDF", "PNG", "JPG", "MP4", "TXT", "ZIP", "TAR",
    "Linux", "Debian", "Windows", "Wine", "Proton", "DXVK", "VKD3D", "Waydroid",
    "Steam", "ClamAV", "GIMP", "Blender", "Krita", "Kdenlive", "LibreOffice", "VLC",
    "KVM", "QEMU", "libvirt", "RDP", "RemoteApp", "FreeRDP", "TPM", "SSH", "GPG",
    "SDDM", "Plasma", "KIO", "XDG", "GB", "MB", "KB", "MHz", "GHz", "W", "Wh",
}
WIDGETS = ("QLabel", "QPushButton", "QCheckBox", "QComboBox", "QLineEdit", "QGroupBox")


def _latin_words(text):
    """The words in a line that are neither names nor placeholders."""
    # A path, a placeholder and a file name are things, not words: /dev/sda, {count},
    # %d and setup.tar.gz are never translated and never a defect.
    stripped = re.sub(r"\{[a-z_]+\}", " ", text)
    stripped = re.sub(r"%\d*\$?[dsp]", " ", stripped)
    stripped = re.sub(r"(?:[\w.-]*/)+[\w.-]+", " ", stripped)
    return [word for word in LATIN_WORD.findall(stripped)
            if word not in TECHNICAL and not PLACEHOLDER.match(word)]


def _keys(node):
    return [key.value for key in node.keys
            if isinstance(key, ast.Constant) and isinstance(key.value, str)]


def _flatten(node, prefix=""):
    """A dict of dicts as dotted keys, so a nested word is found where it lives."""
    out = {}
    for key, value in zip(node.keys, node.values):
        if not (isinstance(key, ast.Constant) and isinstance(key.value, str)):
            continue
        name = prefix + key.value
        if isinstance(value, ast.Dict):
            out.update(_flatten(value, name + "."))
        else:
            out[name] = value
    return out


def _strings(node):
    return [sub.value for sub in ast.walk(node)
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str)]


def table(folder):
    """The English-to-Arabic table `localize()` uses, read from its own module."""
    path = Path(folder) / "localization.py"
    if not path.is_file():
        return {}
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    known = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if not (isinstance(key, ast.Constant) and isinstance(value, ast.Constant)):
                    continue
                if not (isinstance(key.value, str) and isinstance(value.value, str)):
                    continue
                if ARABIC.search(value.value) and not ARABIC.search(key.value):
                    known[key.value] = value.value
    return known


def _how_it_translates(tree):
    """How a module translates: by the bridge table, by keys, or not at all.

    A module that hands `translate()` a key sets its labels in `retranslate()`, so its
    literals are construction defaults and the thing to check is the key, not the text.
    A module that uses the bridge translates the literal itself, so the literal has to
    be in the bridge table.
    """
    bridge = keys = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in ("localize", "_t", "_bridge"):
                bridge = True
            elif name == "translate":
                keys = True
    return "bridge" if bridge else ("keys" if keys else "none")


def _translation_keys(tree):
    """Every key handed to `translate("...")`, which must exist in STRINGS."""
    keys = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and node.args):
            continue
        name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if name != "translate":
            continue
        first = node.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            keys.append((first.value, getattr(node, "lineno", 0)))
    return keys


def scan(folder):
    """Every finding in one folder of modules, sorted by file and line."""
    findings = []
    known = table(folder)
    string_keys = _string_keys(folder)
    for path in sorted(Path(folder).glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as error:  # a file that does not parse is its own finding
            findings.append({"file": path.name, "line": getattr(error, "lineno", 0),
                             "kind": "unreadable", "text": str(error), "word": ""})
            continue
        findings.extend(_pairs(path, tree))
        findings.extend(_unknown_keys(path, tree, string_keys))
        findings.extend(_widgets(path, tree, known, _how_it_translates(tree)))
        findings.extend(_bridged_literals(path, tree, known))
        findings.extend(_table_text(path, tree, known))
        findings.extend(_hand_written_standard(path, tree))
        findings.extend(_static_file_dialog(path, tree))
    return sorted(findings, key=lambda item: (item["file"], item["line"]))


# The words Qt itself draws on a standard button. The program installs Qt's own
# translation for them (see qt_texts), so a module that writes one of these itself puts
# an untranslated English word back on a button that would otherwise speak Arabic.
STANDARD_WORDS = {"OK", "Cancel", "Yes", "No", "Save", "Open", "Close", "Apply", "Discard"}


def _hand_written_standard(path, tree):
    """A standard button given its own English word instead of Qt's translated one."""
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        name = getattr(node.func, "attr", None)
        if name not in ("addButton", "setStandardButtons"):
            continue
        for argument in node.args:
            text = _literal(argument)
            if text.strip("&") in STANDARD_WORDS:
                found.append({"file": path.name, "line": getattr(node, "lineno", 0),
                              "kind": "hand_written_standard_text", "text": text,
                              "word": name})
    return found


# The static QFileDialog calls. They cannot be given the two labels Qt draws from a path
# the Arabic translation does not reach, so every one of them shows an English dialog in
# an Arabic program. The helper in qt_texts is the only place allowed to build one.
STATIC_FILE_DIALOGS = {"getExistingDirectory", "getOpenFileName", "getSaveFileName",
                       "getOpenFileNames"}


def _static_file_dialog(path, tree):
    """A QFileDialog built by a static call instead of through the helper."""
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "attr", None)
        if name not in STATIC_FILE_DIALOGS:
            continue
        owner = getattr(node.func, "value", None)
        if getattr(owner, "id", None) != "QFileDialog":
            continue
        found.append({"file": path.name, "line": getattr(node, "lineno", 0),
                      "kind": "static_file_dialog", "text": name, "word": "QFileDialog"})
    return found


def _string_keys(folder):
    """The keys `translate()` knows: the STRINGS table in the words module."""
    path = Path(folder) / "localization.py"
    if not path.is_file():
        return set()
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    keys = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id == "STRINGS" and isinstance(node.value, ast.Dict):
                keys.update(_keys(node.value))
    return keys


def _unknown_keys(path, tree, string_keys):
    """A translate() key nothing answers: the window would show the key itself."""
    found = []
    for key, line in _translation_keys(tree):
        if key not in string_keys:
            found.append({"file": path.name, "line": line, "kind": "unknown_key",
                          "text": key, "word": "translate"})
    return found


def _pairs(path, tree):
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        keys = _keys(node)
        if "ar" not in keys or "en" not in keys:
            continue
        flat = _flatten(node)
        arabic = {key[len("ar."):]: value for key, value in flat.items() if key.startswith("ar.")}
        english = {key[len("en."):]: value for key, value in flat.items() if key.startswith("en.")}
        for key in sorted(set(english) - set(arabic)):
            found.append({"file": path.name, "line": getattr(english[key], "lineno", 0),
                          "kind": "missing_translation",
                          "text": key, "word": _literal(english[key])})
        for key, value in arabic.items():
            for text in _strings(value):
                if not ARABIC.search(text):
                    continue
                words = _latin_words(text)
                if words:
                    found.append({"file": path.name, "line": getattr(value, "lineno", 0),
                                  "kind": "latin_in_arabic", "text": text,
                                  "word": ", ".join(sorted(set(words)))})
    return found


def _literal(node):
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else ""


def _bridged_literals(path, tree, known):
    """A literal handed to `_t()`/`localize()` that the table has no Arabic for.

    Calling the bridge is not the same as being translated: a string the table does
    not know comes back unchanged, so this is where a screen looks translated and is
    not.
    """
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and node.args):
            continue
        name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if name not in ("_t", "_bridge"):
            continue
        text = _literal(node.args[0])
        if not text or ARABIC.search(text) or text in known:
            continue
        words = _latin_words(text)
        if not words:
            continue
        found.append({"file": path.name, "line": getattr(node, "lineno", 0),
                      "kind": "untranslated_widget", "text": text,
                      "word": ", ".join(sorted(set(words))[:4])})
    return found


TABLE_CALLS = ("setHorizontalHeaderLabels", "setVerticalHeaderLabels")


def _table_text(path, tree, known):
    """Table headers and cells: text that never passes through a widget constructor.

    `localize()` walks labels, buttons, check boxes, line edits and combo boxes. It
    does not walk a table, so a table's headers and its items are a place a screen can
    be entirely English while every other word on it is translated.
    """
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if name in TABLE_CALLS and node.args:
            first = node.args[0]
            if isinstance(first, (ast.List, ast.Tuple)):
                for item in first.elts:
                    text = _literal(item)
                    if not text or ARABIC.search(text) or text in known:
                        continue
                    words = _latin_words(text)
                    if not words:
                        continue
                    found.append({"file": path.name, "line": getattr(item, "lineno", 0),
                                  "kind": "untranslated_table", "text": text,
                                  "word": ", ".join(sorted(set(words))[:4])})
        if name == "QTableWidgetItem" and node.args:
            text = _literal(node.args[0])
            if not text or ARABIC.search(text) or text in known:
                continue
            words = _latin_words(text)
            if len(words) < 2:
                continue
            found.append({"file": path.name, "line": getattr(node, "lineno", 0),
                          "kind": "untranslated_table", "text": text,
                          "word": ", ".join(sorted(set(words))[:4])})
    return found


def _widgets(path, tree, known, how):
    """A widget built from an English sentence, and whether anything translates it."""
    found = []
    if how == "keys":
        return found
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
        if name not in WIDGETS:
            continue
        text = _literal(node.args[0])
        if not text or ARABIC.search(text) or PLACEHOLDER.match(text.strip()):
            continue
        words = _latin_words(text)
        if len(words) < 2:
            continue  # a bare name or a single token is a label, not a sentence
        if text in known:
            continue
        found.append({"file": path.name, "line": getattr(node, "lineno", 0),
                      "kind": "untranslated_widget" if how == "bridge" else "english_only",
                      "text": text, "word": ", ".join(sorted(set(words))[:4])})
    return found


def describe(findings):
    """One line per finding: file, line, what kind, and the words that gave it away."""
    lines = []
    for item in findings:
        lines.append("{file}:{line}: {kind}: {word} | {text}".format(**item))
    return lines
