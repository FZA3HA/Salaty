"""مظهر التطبيق: ألوان وخطوط وأدوات بناء الواجهة."""

from __future__ import annotations

import customtkinter as ctk

from ..constants import assets_dir

# لوحة داكنة عصرية: خلفية شبه سوداء، كروت مسطحة بحدود رفيعة، ولمسة ذهبية واحدة.
_DARK = {
    "BG": "#0B0D11",
    "SURFACE": "#12151B",
    "SURFACE_ALT": "#181C24",
    "SURFACE_HOVER": "#222834",
    "BORDER": "#242B37",
    "BORDER_SOFT": "#1B212B",
    "TEXT": "#F3F5F8",
    "TEXT_MUTED": "#A6AFBE",
    "TEXT_DIM": "#6F7989",
    "GOLD": "#E6BE78",
    "GOLD_HOVER": "#F2D196",
    "GOLD_SOFT": "#B8955B",
    "GOLD_DIM": "#2A2214",
    "GOLD_DIM_HOVER": "#352B1A",
    "GOLD_LINE": "#5A4826",
    "ON_GOLD": "#1A1408",
    "BLUE": "#8FB8E8",
    "DANGER": "#F07178",
    "SUCCESS": "#5FD08A",
}
# الوضع الفاتح: نفس البنية والذهبي، بخلفية فاتحة ونصوص داكنة وتباين واضح.
_LIGHT = {
    "BG": "#E3E7EE",
    "SURFACE": "#FFFFFF",
    "SURFACE_ALT": "#EFF1F5",
    "SURFACE_HOVER": "#E2E6ED",
    "BORDER": "#CBD2DD",
    "BORDER_SOFT": "#DDE2EA",
    "TEXT": "#151A21",
    "TEXT_MUTED": "#46505F",
    "TEXT_DIM": "#74808F",
    "GOLD": "#B98A3E",
    "GOLD_HOVER": "#A67A34",
    "GOLD_SOFT": "#8F6A2F",
    "GOLD_DIM": "#F4EAD3",
    "GOLD_DIM_HOVER": "#EDDCB8",
    "GOLD_LINE": "#D3B978",
    "ON_GOLD": "#241A08",
    "BLUE": "#2F6FBA",
    "DANGER": "#C0392B",
    "SUCCESS": "#1E8E4F",
}

MODE = "dark"  # الوضع المحلول فعلياً: dark | light

BG = _DARK["BG"]
SURFACE = _DARK["SURFACE"]
SURFACE_ALT = _DARK["SURFACE_ALT"]
SURFACE_HOVER = _DARK["SURFACE_HOVER"]
BORDER = _DARK["BORDER"]
BORDER_SOFT = _DARK["BORDER_SOFT"]
TEXT = _DARK["TEXT"]
TEXT_MUTED = _DARK["TEXT_MUTED"]
TEXT_DIM = _DARK["TEXT_DIM"]
GOLD = _DARK["GOLD"]
GOLD_HOVER = _DARK["GOLD_HOVER"]
GOLD_SOFT = _DARK["GOLD_SOFT"]
GOLD_DIM = _DARK["GOLD_DIM"]
GOLD_DIM_HOVER = _DARK["GOLD_DIM_HOVER"]
GOLD_LINE = _DARK["GOLD_LINE"]
ON_GOLD = _DARK["ON_GOLD"]
BLUE = _DARK["BLUE"]
DANGER = _DARK["DANGER"]
SUCCESS = _DARK["SUCCESS"]


def resolve_appearance(value: str) -> str:
    """يحل ``auto`` إلى الوضع الحالي لنظام التشغيل (Windows أولاً)."""
    mode = str(value or "auto").lower()
    if mode in ("dark", "light"):
        return mode
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        with key:
            apps_light, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        return "light" if int(apps_light) == 1 else "dark"
    except Exception:
        return "dark"


def apply_appearance(value: str) -> str:
    """يبدل كل ثوابت الألوان في الوحدة إلى الوضع المطلوب ويعيده."""
    global MODE
    MODE = resolve_appearance(value)
    palette = _LIGHT if MODE == "light" else _DARK
    globals().update(palette)
    try:
        ctk.set_appearance_mode(MODE)
    except Exception:
        pass
    return MODE

RADIUS = 16
RADIUS_SMALL = 10

FONT_FAMILY = "Segoe UI"


class Fonts:
    display: ctk.CTkFont
    title: ctk.CTkFont
    subtitle: ctk.CTkFont
    body: ctk.CTkFont
    body_bold: ctk.CTkFont
    small: ctk.CTkFont
    small_bold: ctk.CTkFont
    tiny: ctk.CTkFont
    prayer: ctk.CTkFont
    link: ctk.CTkFont

    @classmethod
    def setup(cls, scale: float = 1.0) -> None:
        def size(value: int) -> int:
            return max(8, int(round(value * scale)))

        cls.display = ctk.CTkFont(family=FONT_FAMILY, size=size(52), weight="bold")
        cls.title = ctk.CTkFont(family=FONT_FAMILY, size=size(24), weight="bold")
        cls.subtitle = ctk.CTkFont(family=FONT_FAMILY, size=size(17), weight="bold")
        cls.body = ctk.CTkFont(family=FONT_FAMILY, size=size(13))
        cls.body_bold = ctk.CTkFont(family=FONT_FAMILY, size=size(13), weight="bold")
        cls.small = ctk.CTkFont(family=FONT_FAMILY, size=size(11))
        cls.small_bold = ctk.CTkFont(family=FONT_FAMILY, size=size(11), weight="bold")
        cls.tiny = ctk.CTkFont(family=FONT_FAMILY, size=size(10))
        cls.prayer = ctk.CTkFont(family=FONT_FAMILY, size=size(16), weight="bold")
        cls.link = ctk.CTkFont(family=FONT_FAMILY, size=size(13), underline=True)


def icon_path():
    path = assets_dir() / "img" / "salaty.ico"
    if path.is_file():
        return str(path)
    local = assets_dir().parent / "assets" / "img" / "salaty.ico"
    return str(local) if local.is_file() else None


def init_window(window) -> None:
    try:
        ctk.set_appearance_mode(MODE)
    except Exception:
        ctk.set_appearance_mode("dark")
    window.configure(fg_color=BG)
    icon = icon_path()
    if icon:
        try:
            window.iconbitmap(icon)
        except Exception:
            pass
    try:
        window.attributes("-alpha", 1.0)
    except Exception:
        pass


def card(master, **kwargs):
    return ctk.CTkFrame(
        master,
        fg_color=SURFACE,
        corner_radius=RADIUS,
        border_width=1,
        border_color=BORDER_SOFT,
        **kwargs,
    )


def gold_button(master, text: str, command, width: int = 140, height: int = 38):
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=RADIUS_SMALL,
        fg_color=GOLD,
        hover_color=GOLD_HOVER,
        text_color=ON_GOLD,
        font=Fonts.body_bold,
    )


def secondary_button(master, text: str, command, width: int = 120, height: int = 34):
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=RADIUS_SMALL,
        fg_color=SURFACE_ALT,
        hover_color=SURFACE_HOVER,
        border_width=1,
        border_color=BORDER,
        text_color=TEXT,
        font=Fonts.body,
    )


def ghost_button(master, text: str, command, width: int = 100, height: int = 34):
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=RADIUS_SMALL,
        fg_color="transparent",
        hover_color=SURFACE_ALT,
        text_color=TEXT_MUTED,
        font=Fonts.body,
    )


def icon_button(master, text: str, command, width: int = 36, height: int = 36):
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=RADIUS_SMALL,
        fg_color=SURFACE_ALT,
        hover_color=SURFACE_HOVER,
        text_color=TEXT_MUTED,
        font=Fonts.body,
    )


def link_button(master, text: str, command, width: int = 240, height: int = 30):
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        width=width,
        height=height,
        corner_radius=RADIUS_SMALL,
        fg_color="transparent",
        hover_color=SURFACE_ALT,
        text_color=GOLD,
        font=Fonts.link,
    )


def divider(master) -> ctk.CTkFrame:
    return ctk.CTkFrame(master, height=1, fg_color=BORDER_SOFT)


def section_title(master, text: str):
    return ctk.CTkLabel(
        master, text=text, font=Fonts.subtitle, text_color=TEXT, anchor="w"
    )


def hint(master, text: str, color: str = TEXT_DIM):
    return ctk.CTkLabel(
        master,
        text=text,
        font=Fonts.small,
        text_color=color,
        anchor="w",
        justify="left",
        wraplength=620,
    )


def switch(master, text: str, on: bool):
    control = ctk.CTkSwitch(
        master,
        text=text,
        onvalue=True,
        offvalue=False,
        width=44,
        font=Fonts.body,
        text_color=TEXT,
        progress_color=GOLD,
        button_color="#E9EDF3",
        button_hover_color="#FFFFFF",
        fg_color=BORDER,
        border_width=0,
    )
    if on:
        control.select()
    else:
        control.deselect()
    return control


def entry(master, variable, width: int = 140):
    from .. import i18n

    return ctk.CTkEntry(
        master,
        textvariable=variable,
        width=width,
        height=36,
        corner_radius=8,
        fg_color=SURFACE_ALT,
        border_color=BORDER,
        border_width=1,
        text_color=TEXT,
        font=Fonts.body,
        justify="right" if i18n.is_rtl() else "left",
    )
