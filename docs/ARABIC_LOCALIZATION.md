# Arabic and English localization

Patch 161 adds a baseline bilingual environment to the live image:

- Generates `en_US.UTF-8` and `ar_EG.UTF-8` locales.
- Keeps English as the predictable system default while making Egyptian Arabic available to the desktop and applications.
- Installs Noto fonts, XKB data, IBus and m17n input support.
- Configures English (US) and Arabic keyboard layouts with Alt+Shift switching.

## Scope and limits

This configures locale generation and system keyboard defaults; it does not claim that every KDE application is translated or that all interfaces render correctly RTL. Plasma language selection, per-user keyboard persistence, login-screen behavior, font coverage and RTL layout require a real graphical session review. Package availability and successful image integration require the checkpoint build. No locale is forced on the owner's existing host.
