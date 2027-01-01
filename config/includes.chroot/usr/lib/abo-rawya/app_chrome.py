"""The window's own chrome: a title line, a drag offset, and a wallpaper fit.

Geometry and text only. Nothing here creates a window, reads a file or touches
a page's logic: the shell that owns the window asks these questions.
"""
SEPARATOR = " — "

# The see-through layer. The theme owns the base colours; this table owns only
# how much of what is behind each surface shows through, in one place, so a
# surface cannot end up half-glass and half-solid. The card and palette stay
# dark on purpose: white text has to be readable on a light wallpaper too.
GLASS = {
    "backdrop": (10, 16, 32, 168),
    # The title bar is the window's face: dark, so it reads as ours rather
    # than as a pale strip that looks like the desktop's own frame.
    "title_bar": (10, 14, 28, 176),
    "card": (16, 24, 44, 150),
    "card_border": (255, 255, 255, 55),
    "bar": (10, 14, 28, 176),
    "pill": (255, 255, 255, 26),
    "hover_card": (10, 16, 32, 215),
    "palette": (18, 26, 48, 235),
    "scrim": (4, 8, 18, 140),
}
ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def clock_text(moment, arabic=None):
    """A short local clock line: 12-hour, in the language the interface is in."""
    if not hasattr(moment, "hour") or not hasattr(moment, "minute"):
        raise ValueError("A clock reads a time")
    if arabic is None:
        try:
            import localization
            arabic = localization.load_language() == "ar"
        except Exception:
            arabic = False
    if type(arabic) is not bool:
        raise ValueError("Arabic digits is yes or no")
    hour = moment.hour % 12 or 12
    text = str(hour) + ":" + str(moment.minute).zfill(2)
    if arabic:
        text = "".join(ARABIC_DIGITS[int(ch)] if ch.isdigit() else ch for ch in text)
        return text + (" ص" if moment.hour < 12 else " م")
    return text + (" AM" if moment.hour < 12 else " PM")


def title_for(app_name, page=""):
    """One title line: the app, then the page when there is one."""
    if not isinstance(app_name, str) or not app_name.strip():
        raise ValueError("The app needs a name")
    if not isinstance(page, str):
        raise ValueError("A page is text")
    name = app_name.strip()
    where = page.strip()
    return name + SEPARATOR + where if where else name


def bar_height(height, minimum=40, maximum=72):
    """A title bar that keeps a usable share of a short window."""
    if type(height) is not int or height <= 0:
        raise ValueError("A window height is a positive whole number")
    if type(minimum) is not int or type(maximum) is not int or not 0 < minimum <= maximum:
        raise ValueError("Bar limits are positive whole numbers")
    return max(minimum, min(maximum, height // 12))


def drag_offset(press, move):
    """How far the pointer travelled, so the window can follow it."""
    for point in (press, move):
        if not isinstance(point, tuple) or len(point) != 2:
            raise ValueError("A point is a pair of numbers")
        if not all(isinstance(value, (int, float)) for value in point):
            raise ValueError("A point is a pair of numbers")
    return (move[0] - press[0], move[1] - press[1])


def cover_fit(image, screen):
    """Scale and centre a picture so it covers the window without stretching."""
    for pair, name in ((image, "image"), (screen, "screen")):
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("A " + name + " size is a pair")
        if not all(isinstance(value, int) and value > 0 for value in pair):
            raise ValueError("A " + name + " size is two positive whole numbers")
    image_w, image_h = image
    screen_w, screen_h = screen
    scale = max(screen_w / image_w, screen_h / image_h)
    draw_w = max(1, round(image_w * scale))
    draw_h = max(1, round(image_h * scale))
    return {
        "scale": scale,
        "size": (draw_w, draw_h),
        "offset": ((screen_w - draw_w) // 2, (screen_h - draw_h) // 2),
    }


def glass_color(name, alpha=None):
    """One RGBA tuple from the glass table, optionally with another alpha."""
    if name not in GLASS:
        raise ValueError("Unknown glass surface")
    red, green, blue, opacity = GLASS[name]
    if alpha is not None:
        if type(alpha) is not int or not 0 <= alpha <= 255:
            raise ValueError("An alpha is 0 to 255")
        opacity = alpha
    return (red, green, blue, opacity)


def css_color(rgba):
    """An RGBA tuple as the text a stylesheet reads."""
    if not isinstance(rgba, tuple) or len(rgba) != 4:
        raise ValueError("A colour is four numbers")
    if not all(type(value) is int and 0 <= value <= 255 for value in rgba):
        raise ValueError("A colour is four numbers from 0 to 255")
    return "rgba(" + ",".join(str(value) for value in rgba) + ")"


def hex_rgba(value, alpha=255):
    """A theme colour (#rrggbb) as an RGBA tuple with the alpha we want."""
    if not isinstance(value, str) or len(value) != 7 or not value.startswith("#"):
        raise ValueError("A theme colour is #rrggbb")
    if type(alpha) is not int or not 0 <= alpha <= 255:
        raise ValueError("An alpha is 0 to 255")
    try:
        red, green, blue = (int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16))
    except ValueError as exc:
        raise ValueError("A theme colour is #rrggbb") from exc
    return (red, green, blue, alpha)


def task_bar_height(height, minimum=40, maximum=56):
    """A bottom bar that stays a strip on a short window."""
    if type(height) is not int or height <= 0:
        raise ValueError("A window height is a positive whole number")
    if type(minimum) is not int or type(maximum) is not int or not 0 < minimum <= maximum:
        raise ValueError("Bar limits are positive whole numbers")
    return max(minimum, min(maximum, height // 14))


def glass_qss(theme, radius=16):
    """The stylesheet for the see-through surfaces, laid over the theme's own.

    Read-only: the theme still decides the text colour and the corner radius;
    this only replaces the solid fills with the alphas from `GLASS`.
    """
    if not hasattr(theme, "text") or not hasattr(theme, "radius"):
        raise ValueError("Glass needs a theme")
    corner = max(6, min(int(getattr(theme, "radius", radius)), 22))
    card = css_color(glass_color("card"))
    edge = css_color(glass_color("card_border"))
    bar = css_color(glass_color("title_bar"))
    dialog = css_color(glass_color("palette"))
    card_glass = css_color(glass_color("hover_card"))
    chosen = css_color(hex_rgba(getattr(theme, "accent", "#5147ab"), 200))
    return (
        # Labels keep the theme's text colour but must not paint a box: an opaque
        # label on a glass surface reads as a solid patch around the words.
        "QLabel{background:transparent;}"
        # Text on a glass window has to stay readable over a light wallpaper, so
        # the muted lines are a bright grey with a dark edge, not a pale one.
        "#Muted{color:rgba(216,226,244,235);}"
        "#H1,#H2{color:rgba(255,255,255,246);}"
        "#Value{color:rgba(255,255,255,250);}"
        # The title bar is the window's face: a dark tinted strip with the theme's
        # accent under it, so it reads as ours and not as the desktop's own frame.
        "#TitleBar{background:" + css_color(glass_color("title_bar")) + ";border:0;"
        "border-bottom:1px solid " + chosen + ";"
        "border-top-left-radius:" + str(corner) + "px;"
        "border-top-right-radius:" + str(corner) + "px;}"
        "#TitleBar QLabel{color:rgba(255,255,255,246);}"
        "#TitleBar #Muted{color:rgba(198,212,238,190);}"
        "#WindowButton{background:transparent;border:0;}"
        "#WindowButton:hover{background:rgba(255,255,255,30);border-radius:6px;}"
        # Scrollbars are part of the window too: a thin translucent handle on no
        # track, with no arrows, instead of the desktop's grey trough.
        "QScrollBar:vertical{background:transparent;width:12px;margin:4px 3px;}"
        "QScrollBar::handle:vertical{background:rgba(255,255,255,120);"
        "border-radius:5px;min-height:40px;}"
        "QScrollBar::handle:vertical:hover{background:rgba(255,255,255,105);}"
        "QScrollBar:horizontal{background:transparent;height:10px;margin:2px 4px;}"
        "QScrollBar::handle:horizontal{background:rgba(255,255,255,58);"
        "border-radius:5px;min-width:40px;}"
        "QScrollBar::handle:horizontal:hover{background:rgba(255,255,255,105);}"
        "QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0;}"
        "QScrollBar::add-page,QScrollBar::sub-page{background:transparent;}"
        "#Card{background:" + card + ";border:1px solid " + edge + ";"
        "border-radius:" + str(corner) + "px;}"
        "#Card:hover{border:1px solid rgba(255,255,255,110);}"
        "#HoverCard{background:" + card_glass + ";border:1px solid " + edge + ";"
        "border-radius:" + str(corner) + "px;}"
        # The bar and its pills paint their own capsules; the theme must not paint
        # a solid box behind them.
        "#FloatingBar,#BarRow,#BarPill{background:transparent;}"
        "#HoverCard QWidget{background:transparent;}"
        "#BarClock{color:rgba(235,242,255,170);}"
        "#BarValue{color:rgba(255,255,255,240);}"
        "#BarName{color:rgba(190,205,235,180);}"
        "#BarMark{background:rgba(255,255,255,34);border-radius:15px;"
        "color:rgba(255,255,255,240);}"
        "#Palette{background:" + dialog + ";border:1px solid " + edge + ";"
        "border-radius:" + str(corner) + "px;}"
        # Controls: the fields, the menus and the buttons are the window's too. A
        # native box on a glass page reads as a hole in the design.
        "QComboBox,QSpinBox,QLineEdit{background:rgba(255,255,255,22);"
        "border:1px solid rgba(255,255,255,54);border-radius:9px;padding:6px 10px;"
        "color:rgba(255,255,255,240);min-width:130px;selection-background-color:"
        + chosen + ";}"
        "QComboBox:hover,QSpinBox:hover,QLineEdit:hover{"
        "border:1px solid rgba(255,255,255,100);}"
        "QComboBox:focus,QSpinBox:focus,QLineEdit:focus{"
        "border:1px solid rgba(255,255,255,150);}"
        # The arrow is Qt's own: a styled arrow with no image is an invisible one.
        "QComboBox::drop-down{subcontrol-origin:padding;width:18px;border:0;"
        "background:transparent;}"
        "QComboBox QAbstractItemView{background:" + dialog + ";"
        "border:1px solid " + edge + ";border-radius:9px;padding:4px;"
        "selection-background-color:" + chosen + ";color:rgba(255,255,255,240);}"
        "QSpinBox::up-button,QSpinBox::down-button{subcontrol-origin:border;"
        "width:16px;border:0;background:transparent;}"
        "#Primary{background:" + chosen + ";border:0;border-radius:10px;"
        "padding:10px 24px;color:rgba(255,255,255,248);font-weight:600;}"
        "#Primary:hover{background:rgba(255,255,255,46);}"
        "#Ghost{background:rgba(255,255,255,20);border:1px solid rgba(255,255,255,54);"
        "border-radius:9px;padding:7px 14px;color:rgba(255,255,255,240);}"
        "#Ghost:hover{background:rgba(255,255,255,40);}"
        "#SettingsRow{background:rgba(16,24,44,90);border:1px solid rgba(255,255,255,22);"
        "border-radius:10px;}"
        "#PathField{background:rgba(255,255,255,22);border:1px solid rgba(255,255,255,54);"
        "border-radius:9px;padding:6px 10px;color:rgba(255,255,255,240);}"
        "#Palette QLineEdit{background:rgba(255,255,255,26);"
        "border:1px solid rgba(255,255,255,60);border-radius:10px;padding:9px;}"
        "#Palette QListWidget{background:transparent;border:0;}"
        "#Palette QListWidget::item{padding:7px;border-radius:8px;}"
        "#Palette QListWidget::item:selected{background:" + chosen + ";}"
    )
