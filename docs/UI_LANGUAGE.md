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
