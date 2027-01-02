# One language at a time — how the interface is translated, and how that is checked

The desktop speaks Arabic or English, never both in one screen. Two translation paths
exist, and knowing which one a module uses is what makes a missing word findable.

## The two paths

- **By bridge** — a module writes the English sentence on the widget and calls
  `localize(window)` (or wraps the text in `_t()`). `localize` looks the sentence up in
  `localization._WINDOWS_BRIDGE_AR` and replaces it. A sentence the table does not know
  comes back unchanged, so **calling the bridge is not the same as being translated**.
- **By key** — a module asks `translate("hub_subtitle", language)` for a key in
  `localization.STRINGS`. A key nothing answers is returned as the key itself, so a
  typo would show the owner `hub_subtitle` on screen.

## The note about `hub.py`

`Hub.__init__` builds its labels from English literals (`"Your personal workspace"`,
`"Undo theme change"`, `"Import theme JSON"` …). That is deliberate and not a missed
translation: `retranslate()` runs before the window is shown and sets every one of
them from `translate("hub_...")`, and the window calls it again whenever the language
changes. A reader who sees the English literals should look at `retranslate()` before
"fixing" them.

## Tables and dialogs

A table is where the language work hides. Four rules came out of the developer window
and the storage dialog, and the audit now fails on the first one:

- **Every header goes through the bridge.** `setHorizontalHeaderLabels([...])` and
  `QTableWidgetItem(value)` take literals, and a literal that never reaches `_t()` or
  `localize()` is invisible to a reader of the window and to any count of translated
  words. The audit's `untranslated_widget` kind now reads both calls.
- **A description follows the language, a name does not.** The purpose column reads
  «صدفة أوامر / تحرير الكود / مفسّر / تحكم بالإصدارات / بيئة تطوير متكاملة», while
  `Terminal`, `Python`, `Qt Creator`, and the languages `C`, `C++`, `Java`, `SQL` stay as
  they are. The same holds for the package column: `External optional` is a sentence and
  became «خارجي — اختياري»; `konsole` is a package name and stayed.
- **A column that cannot show its text is a lie about the row.** The developer window
  gives the stretch to the column that needs it and the rest to their content; the
  storage dialog grows to the width its columns need, and every cell carries its full
  text as a tooltip for a screen too narrow for that.
- **A row must not be half under the buttons.** Measure the table's own chrome (header
  plus frame) once it is laid out, not from the font: an Arabic header is taller than
  the Latin one the height was guessed from.

Two more, both from the storage dialog:

- **A theme without an alternate-row colour paints white blocks.** `QTableWidget` with
  `setAlternatingRowColors(True)` under a stylesheet that defines no
  `alternate-background-color` draws rows 2+ on the palette's light base, with light
  text on top. The rows are already separated by the grid, so the flag stays off.
- **A path list is Latin, and an Arabic cell will reorder it.** `", ".join(mountpoints)`
  renders `/, /home` as `home/, /`, which reads like a different disk. Wrap the joined
  value in the LRI/PDI isolate (`activity_log.isolate`) the same way the activity log
  does. A bracket pair around a Latin value is the same problem: `Raw capacity (bytes)`
  showed mirrored brackets in Arabic, so the Arabic word drops the brackets instead.

## Qt's own words

A lot of the text in a window is drawn by Qt, not written here: the standard buttons of
every `QMessageBox` and `QDialogButtonBox`, the columns and buttons of a `QFileDialog`,
the copy/paste menu of every text field. Those follow a `QTranslator` on the application,
so `qt_texts.py` installs the Arabic set that ships with Qt (`qtbase_ar.qm`) at start and
again whenever the language changes. Three consequences worth knowing:

- **Installing Arabic turns the application's own direction right-to-left.** A window
  built afterwards starts RTL, so `apply_direction` is now confirmation, not conversion:
  a window that never calls it is still Arabic-shaped, and one that must stay left to
  right (a path field, a digest) has to say so itself.
- **Two labels in `QFileDialog` are not covered by the translation** — «Look in:» and
  «Files of type:» are in the `.qm` but drawn from a path the translator does not reach.
  `qt_texts.file_dialog` sets them (and the file-name label) by hand, which is why every
  file dialog in the tree goes through it and the audit fails on a static
  `QFileDialog.getOpenFileName` anywhere else. The cost is deliberate: a native dialog
  would have taken the system's own Arabic and its own shape, and this one takes the
  program's language and the program's theme instead. A file dialog is a top-level
  window, so the helper also paints it with the same sheet as the window that opened it -
  without that it was the only white window in a dark program.
- **A build without the translations still starts.** `qt_texts` looks in the wheel's
  translations folder and in `/usr/share/qt6/translations`, and does nothing at all when
  it finds none — the windows are then English in those standard places, and nothing else
  changes.

## What counts as a name and stays as it is

Paths (`/dev/sda`, `Africa/Cairo`), formats and standards (`SHA-256`, `UTF-8`, `JSON`),
product names (`KDE`, `Qt`, `Proton`, `Wine`, `Waydroid`), hardware (`BIOS`, `UEFI`,
`NVMe`, `GPU`) and placeholders (`{count}`, `%d`) are not words to translate. The
audit carries that list in `ui_language_audit.TECHNICAL`.

## The audit

`scripts/ui_language_audit.py` reads the modules as source (it imports nothing and
opens no window) and reports, with file and line:

| kind | what it means |
| --- | --- |
| `missing_translation` | the English side of a pair has a key the Arabic side does not |
| `untranslated_widget` | a literal handed to the bridge that the table has no Arabic for |
| `english_only` | a widget sentence in a module that never asks for a translation |
| `unknown_key` | a `translate()` key nothing answers |
| `latin_in_arabic` | an Arabic sentence carrying an untranslated word |
| `unreadable` | a module that does not parse |

`tests/test_ui_language.py` runs it over the shipped tree and fails if any of those
kinds appears, so the same defect cannot come back quietly.

## What the audit found when it was written (patch 511)

Three, and two more once the bridge-coverage rule existed:

- `restore_view.py` — `summary_keep_one` existed in English only, so the singular
  «ملف واحد مطابق» line fell back to English in an Arabic backups screen.
- `file_manager_preview.py` — the toolbar and the places list were literals that never
  reached the bridge, and the words themselves (`Home`, `Documents`, `Downloads`,
  `Trash`, `PLACES`) were not in the table at all.
- `runtime_window.py` — two long VM/Proton sentences went through `_t()` with no Arabic
  behind them.

## The date column, and the one thing that has to happen before the window

Qt's file model writes the date column through `QLocale::system()`, and Qt reads that
**once, when the `QApplication` object is built**. Two consequences, both learned the
hard way (patch 519):

- With no time locale in the environment the cell reads `13:33 2026 12 29` — four
  numbers in a row under a column called "date modified". `QLocale.setDefault(...)`
  does not reach it, and neither does changing `os.environ` after the application
  object exists. `qt_texts.ensure_date_locale()` sets `LC_TIME` and `hub.main()` calls
  it **before** `QApplication`, which is the only place that works.
- The dialog stays **right to left** in Arabic. In an RTL cell `29/12/2026 13:33` is
  laid out as `13:33 29/12/2026` and reads correctly from the right: the date first,
  then the time. Turning the view left to right to make that one cell read as a single
  block moves the name column to the left and mirrors the whole table, so **do not do
  it**: one helper column is not worth an Arabic table that reads backwards.

## The glass sheet assumes a dark window

`app_chrome.glass_qss` paints the words of a combo box, a field and a label **white**,
which is right on Aurora and Arcade and invisible on Paper: the filter box read as an
empty rectangle with an arrow next to it. `qt_texts` now adds `_ON_A_LIGHT_SHEET` after
the glass rules, and only when the theme's own background is light (`_is_light`), so the
dark dialog that was already accepted is unchanged. `tests/test_qt_texts.py` counts the
ink in the filter box on both themes, so a theme whose words vanish fails there.

## Known defect, not fixed here

`developer_studio` does not take the hub's theme: it is a white window inside a dark
program. The window builds its own table and buttons with no sheet from `app_chrome`, so
it needs the same theme wiring the hub has, and that is a separate patch. Recorded here
so it is not rediscovered as a surprise.

**A light theme needs its own set of dark words.** The glass sheet's colours are for a
dark window; a light theme gets `_ON_A_LIGHT_SHEET` on top of it. Any new sheet, panel or
window added later has to **declare its own text colour from the theme** instead of
assuming white: a rule that writes `rgba(255,255,255,…)` is a rule that disappears the
moment someone picks Paper.
