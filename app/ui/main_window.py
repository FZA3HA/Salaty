"""النافذة الرئيسية: لوحة داكنة عصرية مرسومة على Canvas."""

from __future__ import annotations

import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from datetime import timedelta
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

from .. import audio, autostart, fullscreen, geolocation, i18n, notifier, updater
from ..config import AppConfig
from ..config import save as save_config
from ..constants import assets_dir
from ..hijri import format_date as hijri_date
from ..hotkey import GlobalHotkey
from ..prayer_times import PrayerEngine, qibla_bearing
from ..reminders import ReminderEngine, ReminderEvent
from ..single_instance import activate
from ..tray import TrayIcon
from ..tray import available as tray_available
from . import theme
from .adhan_screen import AdhanScreen
from .popup import ReminderPopup
from .settings_window import SettingsWindow

TICK_MS = 1000

W, H = 1180, 845
MIN_SCALE = 0.42
MAX_SCALE = 1.6

GOLD = theme.GOLD
GOLD_SOFT = theme.GOLD_SOFT
GOLD_DEEP = theme.GOLD_SOFT
CREAM = theme.TEXT
WHITE = theme.TEXT
MUTED = theme.TEXT_MUTED
DIM = theme.TEXT_DIM
INK = theme.ON_GOLD

AR_FONT = "Segoe UI"
UI_FONT = "Segoe UI"

ROWS = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
ROW_TOP = 178
ROW_STEP = 67
ROW_H = 60
ROW_X = 52
ROW_W = 380

LINE_COLOR = theme.BORDER_SOFT
TRACK_COLOR = theme.BORDER
ACTIVE_TEXT = theme.GOLD


def _rebind_palette() -> None:
    """يُعيد ربط ثوابت الألوان في الوحدة بقيم الثيم الحالية (بعد تبديل المظهر)."""
    globals().update(
        {
            "GOLD": theme.GOLD,
            "GOLD_SOFT": theme.GOLD_SOFT,
            "GOLD_DEEP": theme.GOLD_SOFT,
            "CREAM": theme.TEXT,
            "WHITE": theme.TEXT,
            "MUTED": theme.TEXT_MUTED,
            "DIM": theme.TEXT_DIM,
            "INK": theme.ON_GOLD,
            "LINE_COLOR": theme.BORDER_SOFT,
            "TRACK_COLOR": theme.BORDER,
            "ACTIVE_TEXT": theme.GOLD,
        }
    )

CARD_LEFT_X = 36
CARD_LEFT_W = 412
CARD_RIGHT_X = 472
CARD_RIGHT_W = 672
CARD_TOP = 112
TIMES_CARD_H = 486
REMINDER_CARD_Y = 624
REMINDER_CARD_H = 128
HERO_CARD_H = 640
HERO_CX = CARD_RIGHT_X + CARD_RIGHT_W / 2

BAR_X1 = 598
BAR_X2 = 1018
BAR_Y = 512
BAR_W = BAR_X2 - BAR_X1

HOTSPOTS = {
    "hide": (36, 38, 140, 78),
    "settings": (148, 38, 284, 78),
    "toggle": (292, 38, 332, 78),
}


class MainWindow(ctk.CTk):
    def __init__(self, config: AppConfig, config_file: Path, first_run: bool = False) -> None:
        theme.apply_appearance(config.ui.appearance)
        _rebind_palette()
        super().__init__()
        theme.Fonts.setup(config.ui.ui_scale)
        self.font_scale = float(config.ui.ui_scale)
        self.config = config
        self.config_path = config_file
        self.first_run = first_run

        self.engine = PrayerEngine(config.location, config.times)
        self.audio = audio.AudioPlayer(config.audio.volume)
        self.reminders = ReminderEngine(config, self.engine)
        self.tray: TrayIcon | None = None
        self.settings_window: SettingsWindow | None = None
        self.popup: ReminderPopup | None = None
        self.adhan_screen: AdhanScreen | None = None
        self._tick_job = None
        self._last_tick = time.monotonic()
        self._closing = False
        self._locating = False
        self._queue: list[ReminderEvent] = []
        self._images: dict[str, ImageTk.PhotoImage] = {}
        self._art_cache: dict[tuple, ImageTk.PhotoImage] = {}
        self._texts: dict[str, int] = {}
        self._rows: dict[str, dict] = {}
        self._buttons: dict[str, dict] = {}
        self._active_row: str | None = None
        self._hover: str | None = None
        self._active_item: int | None = None
        self._dot_item: int | None = None
        self._fill: int | None = None
        self._prev_text: int | None = None
        self._next_text: int | None = None
        self._status: int | None = None
        self._bearing = 0.0
        self._extra_w = 0.0  # عرض منطقي زائد عن التصميم الأساسي (شاشات أعرض) — الكارت الرئيسي يتمدد به
        self._extra_h = 0.0  # ارتفاع منطقي زائد (نوافذ أطول) — الصفوف والكروت تتوزع عليه
        self._row_step = ROW_STEP
        self._bar_y = BAR_Y
        self._resize_job = None
        self._building = False
        self._hotkey: GlobalHotkey | None = None
        self._hotkey_actions: queue.Queue[str] = queue.Queue()

        theme.init_window(self)
        self.title(f"{i18n.t('app_name')} — {i18n.t('tagline')}")

        self.ar = AR_FONT
        self.num = UI_FONT
        self.text_scale = 1.0 if i18n.is_rtl() else 0.88

        self.k = self._initial_scale()
        self.ox = 0.0
        self.oy = 0.0
        width = int(W * self.k)
        height = int(H * self.k)
        window_scale = self._window_scale()
        self.geometry(
            f"{max(1, round(width / window_scale))}x"
            f"{max(1, round(height / window_scale))}"
            f"+{self._left(width)}+{self._top(height)}"
        )
        min_width = max(430, int(W * MIN_SCALE))
        min_height = max(310, int(H * MIN_SCALE))
        self.minsize(
            max(1, round(min_width / window_scale)),
            max(1, round(min_height / window_scale)),
        )
        self.resizable(True, True)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._create_canvas()
        self._hotspots = HOTSPOTS
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)

        self._build()
        self.bind("<Configure>", self._on_configure)
        self.bind("<Control-h>", self._local_stop)
        self.bind("<Control-H>", self._local_stop)

        self._start_tray()
        self._tray_retry = time.monotonic() + 20
        self.popup = ReminderPopup(self, on_hide=self._drain_queue)
        self._start_hotkey()

        self.after(150, self._apply_autostart)
        if self.config.ui.auto_update:
            self.after(4000, self._check_update)
        if first_run:
            self.after(400, self._auto_locate)
        self.refresh()
        self._tick_job = self.after(TICK_MS, self._tick)

    # ------------------------------------------------------------------ #
    def _initial_scale(self) -> float:
        _, _, available_w, available_h = fullscreen.work_area()
        return max(
            MIN_SCALE,
            min(
                1.2,
                (available_w - 48) / W,
                (available_h - 80) / H,
            ),
        )

    def _left(self, width: int) -> int:
        x, _, available_w, _ = fullscreen.work_area()
        return x + max(0, (available_w - width) // 2)

    def _top(self, height: int) -> int:
        _, y, _, available_h = fullscreen.work_area()
        return y + max(0, (available_h - height) // 2)

    def _window_scale(self) -> float:
        """مقياس النافذة في customtkinter (DPI × تكبير النوافذ)."""
        try:
            return max(0.5, float(ctk.ScalingTracker.get_window_scaling(self)))
        except Exception:
            pass
        try:
            return max(0.5, float(self.winfo_fpixels("1i")) / 96.0)
        except Exception:
            return 1.0

    # ------------------------------------------------------------------ #
    # تخطيط متجاوب: العرض الزائد عن التصميم الأساسي يُوزَّع على الكارت الرئيسي
    # ------------------------------------------------------------------ #
    def _hero_w(self) -> float:
        return CARD_RIGHT_W + self._extra_w

    def _hero_cx_now(self) -> float:
        return CARD_RIGHT_X + self._hero_w() / 2

    def _bar_left(self) -> float:
        return self._hero_cx_now() - BAR_W / 2

    def _bar_right(self) -> float:
        return self._hero_cx_now() + BAR_W / 2

    def _col_x(self, fraction: float) -> float:
        """موضع عمود نسبي داخل الكارت الرئيسي (0..1 من عرضه الحالي)."""
        return CARD_RIGHT_X + self._hero_w() * fraction

    def _create_canvas(self) -> None:
        self.canvas = tk.Canvas(
            self,
            highlightthickness=0,
            bd=0,
            bg=theme.BG,
        )
        self.canvas.pack(fill="both", expand=True)

    def _on_configure(self, event) -> None:
        if event.widget is not self or self._building or self._closing:
            return
        if self._resize_job is not None:
            try:
                self.after_cancel(self._resize_job)
            except Exception:
                pass
        self._resize_job = self.after(140, self._apply_resize)

    def _apply_resize(self) -> None:
        self._resize_job = None
        if self._closing:
            return
        width = max(1, self.winfo_width())
        height = max(1, self.winfo_height())
        scale = max(MIN_SCALE, min(MAX_SCALE, min(width / W, height / H)))
        extra = min(900.0, max(0.0, width / scale - W))
        extra_h = min(700.0, max(0.0, height / scale - H))
        # نافذة أعرض/أطول من التصميم: ابدأ من الزاوية ومدّد التخطيط بدل فراغات سوداء.
        ox = 0.0 if extra > 0.5 else max(0.0, (width - W * scale) / 2)
        oy = 0.0 if extra_h > 0.5 else max(0.0, (height - H * scale) / 2)
        if (
            abs(scale - self.k) < 0.004
            and abs(ox - self.ox) < 0.5
            and abs(oy - self.oy) < 0.5
            and abs(extra - self._extra_w) < 2.0
            and abs(extra_h - self._extra_h) < 2.0
        ):
            return
        self.k = scale
        self.ox = ox
        self.oy = oy
        self._extra_w = extra
        self._extra_h = extra_h
        self._build()
        self.refresh()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        self._building = True
        try:
            self.canvas.delete("all")
            self._texts = {}
            self._rows = {}
            self._buttons = {}
            self._active_row = None
            self._hover = None
            self._active_item = None
            self._dot_item = None
            self._fill = None
            self._prev_text = None
            self._next_text = None
            self._status = None
            self._images = {}
            self.canvas.configure(cursor="")

            # الأبعاد الفعلية قد تتجاوز التصميم الأساسي — احسب التمديد الأفقي والرأسي الآن.
            win_w = self.winfo_width()
            win_h = self.winfo_height()
            if win_w > 300:
                self._extra_w = min(900.0, max(0.0, win_w / self.k - W))
                if self._extra_w > 0.5:
                    self.ox = 0.0
            if win_h > 300:
                self._extra_h = min(700.0, max(0.0, win_h / self.k - H))
                if self._extra_h > 0.5:
                    self.oy = 0.0
            self._row_step = ROW_STEP + self._extra_h / 5

            self._build_background()
            self._build_cards()
            self._build_topbar()
            self._build_times()
            self._build_reminder()
            self._build_hero()
            self._build_footer()
        finally:
            self._building = False

    def _hit(self, x: float, y: float) -> str | None:
        base_x = (x - self.ox) / self.k
        base_y = (y - self.oy) / self.k
        for name, (x1, y1, x2, y2) in self._hotspots.items():
            if x1 <= base_x <= x2 and y1 <= base_y <= y2:
                return name
        return None

    def _on_motion(self, event) -> None:
        target = self._hit(event.x, event.y)
        if target == self._hover:
            return
        self._hover = target
        for key, button in self._buttons.items():
            self.canvas.itemconfigure(
                button["item"],
                image=button["hover"] if key == target else button["normal"],
            )
        self.canvas.configure(cursor="hand2" if target else "")

    def _on_leave(self, _event=None) -> None:
        if self._hover is None:
            return
        self._hover = None
        for button in self._buttons.values():
            self.canvas.itemconfigure(button["item"], image=button["normal"])
        self.canvas.configure(cursor="")

    def _on_click(self, event) -> None:
        target = self._hit(event.x, event.y)
        if target == "settings":
            self.open_settings()
        elif target == "hide":
            self.hide_window()
        elif target == "toggle":
            self._toggle_reminders()

    # ------------------------------------------------------------------ #
    # أدوات الرسم
    # ------------------------------------------------------------------ #
    def _pos(self, x: float, y: float) -> tuple[float, float]:
        return self.ox + x * self.k, self.oy + y * self.k

    def _remember(self, key: tuple, photo: ImageTk.PhotoImage) -> ImageTk.PhotoImage:
        if len(self._art_cache) >= 220:
            self._art_cache.clear()
        self._art_cache[key] = photo
        return photo

    def _rounded(
        self,
        key: str,
        width: float,
        height: float,
        radius: float,
        fill: str,
        outline: str | None = None,
        border: float = 0,
        gradient_to: str | None = None,
    ) -> ImageTk.PhotoImage:
        """بطاقة مستديرة — بتدرّج رأسي اختياري يعطي إحساس عمق ثلاثي الأبعاد مسطح."""
        w = max(1, int(round(width * self.k)))
        h = max(1, int(round(height * self.k)))
        r = max(0.0, min(radius * self.k, w / 2, h / 2))
        bw = max(1, int(round(border * self.k))) if outline and border > 0 else 0
        cache_key = ("rr", w, h, round(r, 2), fill, outline, bw, gradient_to, theme.MODE)
        photo = self._art_cache.get(cache_key)
        if photo is None:
            scale = 4
            big = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
            if gradient_to:
                # تدرّج رأسي ناعم بين اللونين
                grad = Image.composite(
                    Image.new("RGB", (w * scale, h * scale), gradient_to),
                    Image.new("RGB", (w * scale, h * scale), fill),
                    Image.linear_gradient("L").resize((w * scale, h * scale)),
                ).convert("RGBA")
                mask = Image.new("L", (w * scale, h * scale), 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    (0, 0, w * scale - 1, h * scale - 1),
                    radius=max(0, int(round(r * scale))),
                    fill=255,
                )
                big.paste(grad, (0, 0), mask)
            else:
                ImageDraw.Draw(big).rounded_rectangle(
                    (0, 0, w * scale - 1, h * scale - 1),
                    radius=max(0, int(round(r * scale))),
                    fill=fill,
                )
            if outline and bw:
                ImageDraw.Draw(big).rounded_rectangle(
                    (bw * scale // 2, bw * scale // 2, w * scale - 1 - bw * scale // 2, h * scale - 1 - bw * scale // 2),
                    radius=max(0, int(round(r * scale))),
                    outline=outline,
                    width=bw * scale,
                )
            image = big.resize((w, h), Image.Resampling.LANCZOS)
            photo = self._remember(cache_key, ImageTk.PhotoImage(image))
        self._images[key] = photo
        return photo

    def _shadow(self, key: str, width: float, height: float, radius: float) -> bool:
        """ظل ناعم خلف البطاقة (عمق 3D هادئ) — يُرسم قبل البطاقة نفسها."""
        w = max(1, int(round(width * self.k)))
        h = max(1, int(round(height * self.k)))
        pad = int(round(26 * self.k)) + 8
        dx = int(round(6 * self.k))
        dy = int(round(12 * self.k))
        alpha = 52 if theme.MODE == "light" else 120
        cache_key = ("shadow", w, h, pad, dx, dy, round(radius * self.k, 2), alpha)
        photo = self._art_cache.get(cache_key)
        if photo is None:
            big = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
            ImageDraw.Draw(big).rounded_rectangle(
                (pad + dx, pad + dy, pad + dx + w - 1, pad + dy + h - 1),
                radius=max(0, int(round(radius * self.k))),
                fill=(0, 0, 0, alpha),
            )
            big = big.filter(ImageFilter.GaussianBlur(max(2, int(round(9 * self.k)))))
            photo = self._remember(cache_key, ImageTk.PhotoImage(big))
        self._images[key] = photo
        return True

    def _place_card(self, key: str, x: float, y: float, w: float, h: float, r: float) -> None:
        if self._shadow(f"{key}_shadow", w, h, r):
            pad = 26 * self.k + 8
            self.canvas.create_image(
                *self._pos(x - pad / self.k, y - pad / self.k),
                anchor="nw",
                image=self._images[f"{key}_shadow"],
            )
        self._place(key, x, y)

    def _art(
        self,
        key: str,
        relative: str,
        width: int,
        height: int,
        mode: str = "RGBA",
    ) -> bool:
        width = max(1, int(width))
        height = max(1, int(height))
        cache_key = ("art", relative, width, height, mode)
        photo = self._art_cache.get(cache_key)
        if photo is None:
            path = assets_dir() / relative
            if not path.is_file():
                return False
            image = Image.open(path).convert(mode)
            if image.size != (width, height):
                image = image.resize((width, height), Image.Resampling.LANCZOS)
            photo = self._remember(cache_key, ImageTk.PhotoImage(image))
        self._images[key] = photo
        return True

    def _place(self, key: str, x: float, y: float, anchor: str = "nw") -> int:
        return self.canvas.create_image(
            *self._pos(x, y), anchor=anchor, image=self._images[key]
        )

    def _icon(self, key: str, name: str, size: float, cx: float, cy: float) -> None:
        px = max(1, int(round(size * self.k)))
        if self._art(key, f"art/icons/{name}.png", px, px):
            self.canvas.create_image(*self._pos(cx, cy), image=self._images[key])

    def _measure(self, text: str, size: float, bold: bool = False) -> float:
        font = tkfont.Font(
            family=self.ar,
            size=-max(8, int(round(size * self.font_scale))),
            weight="bold" if bold else "normal",
        )
        return float(font.measure(text))

    def _text(
        self,
        x: float,
        y: float,
        text: str = "",
        *,
        anchor: str = "center",
        size: float = 28,
        fill: str | None = None,
        bold: bool = True,
        family: str | None = None,
        tags: tuple[str, ...] = (),
        key: str | None = None,
    ) -> int:
        if family is None:
            size *= self.text_scale
        if fill is None:
            fill = theme.TEXT
        font = (
            family or self.ar,
            -max(8, int(size * self.k * self.font_scale)),
            "bold" if bold else "normal",
        )
        item = self.canvas.create_text(
            *self._pos(x, y),
            text=text,
            anchor=anchor,
            fill=fill,
            font=font,
            tags=tags,
            justify="center",
        )
        if key:
            self._texts[key] = item
        return item

    def _line(self, x1: float, y1: float, x2: float, y2: float, fill: str, width: float = 1.0) -> int:
        return self.canvas.create_line(
            *self._pos(x1, y1),
            *self._pos(x2, y2),
            fill=fill,
            width=max(1, int(round(width * self.k))),
        )

    # ------------------------------------------------------------------ #
    # عناصر الواجهة
    # ------------------------------------------------------------------ #
    def _build_background(self) -> None:
        """خلفية بتدرّج رأسي خفيف (عمق 2D/3D) تملأ النافذة كلها مهما كان حجمها."""
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 50:
            w = max(1, int(round(W * self.k)))
        if h <= 50:
            h = max(1, int(round(H * self.k)))
        top_color = theme.SURFACE_ALT if theme.MODE == "dark" else theme.SURFACE
        cache_key = ("bggrad", w, h, top_color, theme.BG, theme.MODE)
        photo = self._art_cache.get(cache_key)
        if photo is None:
            grad = Image.composite(
                Image.new("RGB", (w, h), theme.BG),
                Image.new("RGB", (w, h), top_color),
                Image.linear_gradient("L").resize((w, h)),
            )
            photo = self._remember(cache_key, ImageTk.PhotoImage(grad.convert("RGB")))
        self._images["bg"] = photo
        self.canvas.create_image(0, 0, anchor="nw", image=photo)

    def _build_cards(self) -> None:
        eh = self._extra_h
        self._rounded("card_times", CARD_LEFT_W, TIMES_CARD_H + eh, 20, theme.SURFACE, theme.BORDER_SOFT, 1)
        self._place_card("card_times", CARD_LEFT_X, CARD_TOP, CARD_LEFT_W, TIMES_CARD_H + eh, 20)

        self._rounded(
            "card_reminder", CARD_LEFT_W, REMINDER_CARD_H, 20, theme.SURFACE, theme.BORDER_SOFT, 1
        )
        self._place_card(
            "card_reminder",
            CARD_LEFT_X,
            REMINDER_CARD_Y + eh,
            CARD_LEFT_W,
            REMINDER_CARD_H,
            20,
        )

        hero_w = self._hero_w()
        self._rounded(
            "card_hero",
            hero_w,
            HERO_CARD_H + eh,
            24,
            theme.SURFACE,
            theme.BORDER_SOFT,
            1,
            gradient_to=theme.SURFACE_ALT,
        )
        self._place_card("card_hero", CARD_RIGHT_X, CARD_TOP, hero_w, HERO_CARD_H + eh, 24)

    def _top_button(
        self,
        key: str,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        icon: str,
        icon_size: float,
        radius: float,
        text_size: float = 15,
    ) -> None:
        cy = y + h / 2
        cx = x + w / 2
        self._rounded(f"btn_{key}", w, h, radius, theme.SURFACE_ALT, theme.BORDER, 1)
        self._rounded(f"btn_{key}_hover", w, h, radius, theme.SURFACE_HOVER, theme.BORDER, 1)
        item = self._place(f"btn_{key}", x, y)
        self._buttons[key] = {
            "item": item,
            "normal": self._images[f"btn_{key}"],
            "hover": self._images[f"btn_{key}_hover"],
        }
        if not text:
            self._icon(f"btn_{key}_icon", icon, icon_size, cx, cy)
            return
        tw = self._measure(text, text_size, bold=True)
        gap = 8
        total = icon_size + gap + tw
        left = cx - total / 2
        if i18n.is_rtl():
            icon_cx = left + tw + gap + icon_size / 2
            text_x = left + tw
            anchor = "e"
        else:
            icon_cx = left + icon_size / 2
            text_x = left + icon_size + gap
            anchor = "w"
        self._icon(f"btn_{key}_icon", icon, icon_size, icon_cx, cy)
        self._text(text_x, cy, text, anchor=anchor, size=text_size, fill=CREAM, bold=True, family=self.ar)

    def _build_topbar(self) -> None:
        # الشعار وحده بخلفيته الشفافة الأصلية — بدون أي بلاطة خلفه، ويتبع الحافة اليمنى للنافذة.
        right = self._extra_w
        size = max(1, int(round(44 * self.k)))
        if self._art("emblem", "img/emblem.png", size, size):
            self.canvas.create_image(*self._pos(1122 + right, 58), image=self._images["emblem"])
        self._text(1082 + right, 48, i18n.t("app_name"), anchor="e", size=30, fill=CREAM)
        self._text(1082 + right, 74, i18n.t("tagline"), anchor="e", size=14, fill=MUTED, bold=False)

        self._top_button("hide", 36, 38, 104, 40, i18n.t("minimize"), "hide", 16, 12)
        self._top_button("settings", 148, 38, 136, 40, i18n.t("settings"), "gear", 16, 12)
        self._top_button("toggle", 292, 38, 40, 40, "", "bell", 18, 20)

        self._rounded("dot_on", 12, 12, 6, GOLD, theme.BG, 2)
        self._rounded("dot_off", 12, 12, 6, "#4B5364", theme.BG, 2)
        self._dot_item = self.canvas.create_image(
            *self._pos(324, 46), image=self._images["dot_on"]
        )

    def _build_times(self) -> None:
        self._icon("ic_calendar", "calendar", 18, 415, 148)
        self._text(398, 148, i18n.t("today"), anchor="e", size=24, fill=CREAM)

        for index in range(len(ROWS)):
            self._rounded(f"row_bg_{index}", ROW_W, ROW_H, 12, theme.SURFACE_ALT)
            self._place(f"row_bg_{index}", ROW_X, ROW_TOP + index * self._row_step)

        self._rounded(
            "row_bg_active", ROW_W, ROW_H, 12, theme.GOLD_DIM, theme.GOLD_LINE, 1
        )
        self._active_item = self.canvas.create_image(
            0, 0, anchor="nw", image=self._images["row_bg_active"], state="hidden"
        )

        for index, key in enumerate(ROWS):
            center = ROW_TOP + index * self._row_step + ROW_H / 2
            name = self._text(410, center, i18n.prayer_name(key), anchor="e", size=23, fill=CREAM)
            value = self._text(
                72, center, "—", anchor="w", size=22, fill=CREAM, family=self.num
            )
            self._rows[key] = {"name": name, "time": value}

    def _build_reminder(self) -> None:
        cy = REMINDER_CARD_Y + self._extra_h + REMINDER_CARD_H / 2
        badge_cx = 401
        self._rounded("rem_badge", 46, 46, 23, theme.GOLD_DIM, theme.GOLD_LINE, 1)
        self._place("rem_badge", badge_cx - 23, cy - 23)
        self._icon("rem_bell", "bell", 22, badge_cx, cy)
        self._text(364, cy - 15, "", anchor="e", size=15, fill=MUTED, bold=False, key="reminder_label")
        self._text(364, cy + 15, "", anchor="e", size=20, fill=CREAM, key="phrase")

    def _build_hero(self) -> None:
        cx = self._hero_cx_now()
        bar_left = self._bar_left()
        bar_right = self._bar_right()
        eh = self._extra_h
        self._bar_y = BAR_Y + eh * 0.52
        self._rounded("hero_badge", 176, 36, 18, theme.GOLD_DIM, theme.GOLD_LINE, 1)
        self._place("hero_badge", cx - 88, 154 + eh * 0.10)
        self._text(cx, 172 + eh * 0.10, i18n.t("next_prayer"), size=15, fill=GOLD)

        self._text(cx, 266 + eh * 0.22, "—", size=78, fill=GOLD, key="hero_name")
        self._text(
            cx,
            372 + eh * 0.34,
            "--:--:--",
            size=74,
            fill=WHITE,
            family=self.num,
            key="hero_countdown",
        )

        self._rounded("pill_time", 204, 40, 20, theme.SURFACE_ALT, theme.BORDER, 1)
        self._place("pill_time", cx - 102, 428 + eh * 0.44)
        self._text(
            cx, 448 + eh * 0.44, "—", size=18, fill=CREAM, bold=False, key="hero_time"
        )

        self._rounded("bar_track", BAR_W, 8, 4, TRACK_COLOR)
        self._place("bar_track", bar_left, self._bar_y - 4)
        self._fill = self.canvas.create_line(
            *self._pos(bar_left, self._bar_y),
            *self._pos(bar_left + 0.1, self._bar_y),
            width=max(4, int(8 * self.k)),
            fill=GOLD,
            capstyle=tk.ROUND,
        )
        self._prev_text = self._text(
            bar_left, self._bar_y + 28, "", anchor="w", size=13, fill=DIM, bold=False
        )
        self._next_text = self._text(
            bar_right, self._bar_y + 28, "", anchor="e", size=13, fill=DIM, bold=False
        )

        # فواصل وأعمدة المعلومات تتوزع على عرض الكارت الحالي مهما اتسع، وتلتصق بقاعه مهما طالت النافذة.
        self._line(
            CARD_RIGHT_X + 32, 582 + eh, CARD_RIGHT_X + self._hero_w() - 32, 582 + eh, LINE_COLOR, 1
        )
        self._line(self._col_x(235 / 672), 604 + eh, self._col_x(235 / 672), 696 + eh, LINE_COLOR, 1)
        self._line(self._col_x(437 / 672), 604 + eh, self._col_x(437 / 672), 696 + eh, LINE_COLOR, 1)

        date_cx = self._col_x(539 / 672)
        self._text(date_cx, 622 + eh, i18n.t("footer_date"), size=14, fill=MUTED, bold=False)
        self._text(date_cx, 656 + eh, "—", size=15, fill=CREAM, bold=False, key="hero_date")
        self._text(date_cx, 682 + eh, "—", size=13, fill=GOLD_SOFT, bold=False, key="hero_hijri")

        self._text(cx, 622 + eh, i18n.t("footer_location"), size=14, fill=MUTED, bold=False)
        self._text(cx, 662 + eh, "—", size=19, fill=CREAM, key="hero_location")

        qibla_cx = self._col_x(133 / 672)
        self._text(qibla_cx, 622 + eh, i18n.t("footer_qibla"), size=14, fill=MUTED, bold=False)
        self._text(qibla_cx, 662 + eh, "—", size=26, fill=CREAM, key="hero_qibla")

    def _build_footer(self) -> None:
        foot_y = 793 + self._extra_h
        self._text(36, foot_y, i18n.t("brand"), anchor="w", size=14, fill=DIM, bold=False)
        self._status = self._text(
            1144 + self._extra_w, foot_y, "", anchor="e", size=12, fill=DIM, bold=False
        )

    # ------------------------------------------------------------------ #
    def _start_tray(self) -> bool:
        if self.tray is not None or not tray_available():
            return self.tray is not None
        tray = TrayIcon(
            on_open=lambda: self.after(0, self.show_window),
            on_settings=lambda: self.after(0, self.open_settings),
            on_stop_adhan=lambda: self.after(0, self._stop_adhan),
            on_toggle=lambda: self.after(0, self._toggle_reminders),
            on_quit=lambda: self.after(0, self.quit_app),
        )
        if not tray.start():
            return False
        self.tray = tray
        tray.set_paused(not self.config.reminders.enabled)
        return True

    def _apply_autostart(self) -> None:
        autostart.apply(self.config.ui.autostart)

    # ------------------------------------------------------------------ #
    def _auto_locate(self) -> None:
        if self._locating:
            return
        self._locating = True
        self._set_status(i18n.t("detecting"))

        def worker() -> None:
            result = geolocation.detect()
            self.after(0, lambda: self._located(result))

        threading.Thread(target=worker, daemon=True).start()

    def _located(self, result) -> None:
        self._locating = False
        if result is None:
            self._set_status(i18n.t("detect_failed"), error=True)
            self.refresh()
            return
        geolocation.apply(self.config, result)
        save_config(self.config, self.config_path)
        self.engine = PrayerEngine(self.config.location, self.config.times)
        self.reminders = ReminderEngine(self.config, self.engine)
        self.refresh()
        self._set_status(f"{result.city} — {result.timezone}")

    # ------------------------------------------------------------------ #
    def refresh(self) -> None:
        now = self.engine.now()
        hour_format = "12"
        try:
            today = self.engine.day(now.date())
            next_prayer = self.engine.next_prayer(now)
        except Exception as error:
            self._set_status(str(error), error=True)
            return

        for key, row in self._rows.items():
            slot = today.get(key)
            self.canvas.itemconfigure(row["time"], text=slot.format(hour_format) if slot else "—")

        # ظهر الجمعة يُعرض باسم «صلاة الجمعة» في يومه فقط.
        if "dhuhr" in self._rows:
            dhuhr_name = i18n.prayer_name_for("dhuhr", today.day)
            if getattr(self, "_dhuhr_name", None) != dhuhr_name:
                self._dhuhr_name = dhuhr_name
                self.canvas.itemconfigure(self._rows["dhuhr"]["name"], text=dhuhr_name)

        active = None
        if next_prayer is not None and not next_prayer.is_tomorrow:
            active = next_prayer.slot.key

        if active != self._active_row:
            self._active_row = active
            for key, row in self._rows.items():
                on = key == active
                color = ACTIVE_TEXT if on else CREAM
                self.canvas.itemconfigure(row["name"], fill=color)
                self.canvas.itemconfigure(row["time"], fill=color)
            if active is None:
                self.canvas.itemconfigure(self._active_item, state="hidden")
            else:
                index = ROWS.index(active)
                self.canvas.coords(
                    self._active_item, *self._pos(ROW_X, ROW_TOP + index * self._row_step)
                )
                self.canvas.itemconfigure(self._active_item, state="normal")

        if next_prayer is not None:
            countdown = next_prayer.countdown(self.config.ui.show_seconds)
            time_text = next_prayer.slot.format(hour_format)
            self.canvas.itemconfigure(self._texts["hero_name"], text=next_prayer.slot.name)
            self.canvas.itemconfigure(self._texts["hero_countdown"], text=countdown)
            self.canvas.itemconfigure(
                self._texts["hero_time"],
                text=f"{i18n.t('adhan_at')}  ·  {time_text}",
            )
            bar_left = self._bar_left()
            bar_y = getattr(self, "_bar_y", BAR_Y)
            end_x = bar_left + BAR_W * next_prayer.progress
            self.canvas.coords(
                self._fill,
                *self._pos(bar_left, bar_y),
                *self._pos(max(bar_left + 0.1, end_x), bar_y),
            )
            previous = next_prayer.previous
            prev_label = (
                f"{previous.name} · {previous.format(hour_format)}" if previous else ""
            )
            self.canvas.itemconfigure(self._prev_text, text=prev_label)
            self.canvas.itemconfigure(
                self._next_text, text=f"{next_prayer.slot.name} · {time_text}"
            )

            if self.tray is not None:
                self.tray.set_tooltip(
                    f"{i18n.t('app_name')} — {next_prayer.slot.name} {time_text} — {countdown}"
                )
        else:
            for key in ("hero_name", "hero_countdown", "hero_time"):
                self.canvas.itemconfigure(self._texts[key], text="—")
            self.canvas.itemconfigure(self._prev_text, text="")
            self.canvas.itemconfigure(self._next_text, text="")

        location = self.config.location
        try:
            self._bearing = qibla_bearing(location.latitude, location.longitude)
        except Exception:
            self._bearing = 0.0

        self.canvas.itemconfigure(
            self._texts["hero_qibla"],
            text=i18n.localize_digits(f"{self._bearing:.0f}°"),
        )
        self.canvas.itemconfigure(
            self._texts["hero_location"], text=location.label() or i18n.t("location_unknown")
        )
        separator = "،" if i18n.is_rtl() else ","
        short = not i18n.is_rtl()
        self.canvas.itemconfigure(
            self._texts["hero_date"],
            text=i18n.localize_digits(
                f"{i18n.weekday_name(now.weekday(), short)}{separator}\u200e {now.day}\u200e "
                f"{i18n.month_name(now.month - 1, short)}\u200e {now.year}"
            ),
        )
        hijri_text = hijri_date(now.date()) or "—"
        if i18n.is_rtl() and hijri_text != "—":
            hijri_text = "\u200f" + hijri_text
        self.canvas.itemconfigure(self._texts["hero_hijri"], text=hijri_text)

        pre_minutes = (
            self.config.reminders.pre_for(next_prayer.slot.key, next_prayer.slot.time)
            if next_prayer is not None
            else self.config.reminders.pre_minutes
        )
        enabled = self.config.reminders.enabled
        reminders_active = enabled and pre_minutes > 0
        self.canvas.itemconfigure(
            self._texts["reminder_label"],
            text=(
                i18n.t(
                    "pre_note", minutes=i18n.localize_digits(str(pre_minutes))
                )
                if pre_minutes > 0
                else i18n.t("reminder_before")
            ),
        )
        self.canvas.itemconfigure(
            self._texts["phrase"],
            text=(
                i18n.t("reminder_phrase")
                if reminders_active
                else i18n.t("notifications_off")
            ),
            fill=CREAM if reminders_active else MUTED,
        )

        if self._dot_item is not None:
            self.canvas.itemconfigure(
                self._dot_item,
                image=self._images["dot_on" if enabled else "dot_off"],
            )
        self.canvas.itemconfigure(
            self._texts["hero_name"], fill=GOLD if enabled else GOLD_SOFT
        )

    def _tick(self) -> None:
        if self._closing:
            return
        try:
            while True:
                try:
                    action = self._hotkey_actions.get_nowait()
                except queue.Empty:
                    break
                if action == "stop":
                    self._stop_adhan()

            self.refresh()
            if self.tray is None and time.monotonic() >= self._tray_retry:
                self._tray_retry = time.monotonic() + 20
                self._start_tray()
            for event in self.reminders.poll():
                self._handle_event(event)
            if self.reminders.has_changes:
                save_config(self.config, self.config_path)
                self.reminders.clear_changes()
        except Exception as error:
            self._set_status(f"{i18n.t('error')}: {error}", error=True)
        finally:
            self._last_tick = time.monotonic()
            if not self._closing:
                self._tick_job = self.after(TICK_MS, self._tick)

    # ------------------------------------------------------------------ #
    def _handle_event(self, event: ReminderEvent) -> None:
        if event.kind == "salawat":
            notifier.notify(event.title, event.body, silent=True)
            if self.tray is not None:
                self.tray.notify(event.title, event.body)
            # إشعارات ويندوز الصامتة قد تُكتم (Focus Assist) أو تُدفن في مركز
            # الإشعارات فلا يراها المستخدم — النافذة الزجاجية تضمن ظهورها فعلياً
            # وتختفي تلقائياً بعد 5 ثوانٍ (بلا أزرار لأنها بلا إجراءات).
            if self.popup is not None and not self.popup.is_visible():
                self.popup.show_event(
                    event,
                    on_prayed=self._prayed,
                    on_snooze=self._snooze,
                    snooze_minutes=self.config.reminders.snooze_minutes,
                )
            return

        if (
            self.popup is not None
            and self.popup.is_visible()
            and self.popup.current_actions()
        ):
            self._queue.append(event)
            return
        self._present(event)

    def _present(self, event: ReminderEvent) -> None:
        if event.kind in ("pre", "catchup", "missed", "missed2"):
            self.audio.play_alert(self._event_volume())
        elif event.kind == "adhan":
            self.audio.play_prayer(
                event.prayer_key, self.config, volume=self._event_volume()
            )
            if not audio.playlist(event.prayer_key, self.config):
                self._set_status(i18n.t("audio_missing"), error=True)
            self._show_adhan_screen(event)
            return

        if self.popup is not None:
            self.popup.show_event(
                event,
                on_prayed=self._prayed,
                on_snooze=self._snooze,
                snooze_minutes=self.config.reminders.snooze_minutes,
            )

    def _adhan_iqama_at(self, event: ReminderEvent):
        try:
            slot = self.engine.today().get(event.prayer_key)
        except Exception:
            slot = None
        if slot is None:
            return None
        iqama = self.config.reminders.iqama_for(event.prayer_key)
        if iqama <= 0:
            return None
        return slot.time + timedelta(minutes=iqama)

    def _show_adhan_screen(self, event: ReminderEvent) -> None:
        if self.adhan_screen is not None:
            try:
                if self.adhan_screen.is_open():
                    self.adhan_screen.close()
            except Exception:
                pass
            self.adhan_screen = None
        now = self.engine.now()
        separator = "،" if i18n.is_rtl() else ","
        short = not i18n.is_rtl()
        gregorian = i18n.localize_digits(
            f"{i18n.weekday_name(now.weekday(), short)}{separator} {now.day} "
            f"{i18n.month_name(now.month - 1, short)} {now.year}"
        )
        hijri_text = hijri_date(now.date()) or ""
        if i18n.is_rtl() and hijri_text:
            hijri_text = "\u200f" + hijri_text
        # تُقفل الشاشة عند انتهاء صوت الأذان فعلياً (+ ثانية سماح)،
        # بدل الانتظار حتى وقت الإقامة الذي قد يتأخر 15-20 دقيقة.
        duration = self.audio.playlist_duration(event.prayer_key, self.config)
        close_at = now + timedelta(seconds=duration + 1.0) if duration else None
        self.adhan_screen = AdhanScreen(
            self,
            event,
            self._adhan_iqama_at(event),
            gregorian,
            hijri_text,
            on_stop=self._stop_adhan,
            on_iqama=lambda: self.audio.play_alert(self._event_volume()),
            ui_scale=float(self.config.ui.ui_scale),
            close_at=close_at,
        )

    def _drain_queue(self) -> None:
        if self._closing or self.popup is None:
            return
        while self._queue:
            event = self._queue.pop(0)
            if event.key and self.config.state.has("prayed", event.key):
                continue
            self._present(event)
            return

    def _event_volume(self) -> int:
        volume = self.config.audio.volume
        if (
            self.config.audio.duck_in_fullscreen
            and fullscreen.foreground_is_fullscreen()
        ):
            volume = min(volume, self.config.audio.fullscreen_volume)
        return volume

    def _prayed(self, key: str) -> None:
        self._queue = [event for event in self._queue if event.key != key]
        self.reminders.mark_prayed(key)
        save_config(self.config, self.config_path)
        self._set_status(i18n.t("prayed_thanks"))

    def _snooze(self, key: str) -> None:
        self._queue = [event for event in self._queue if event.key != key]
        self.reminders.snooze(key)
        save_config(self.config, self.config_path)
        self._set_status(
            i18n.t("snoozed_toast", minutes=self.config.reminders.snooze_minutes)
        )

    def _set_status(self, text: str, error: bool = False) -> None:
        if self._status is None:
            return
        try:
            self.canvas.itemconfigure(
                self._status, text=text[:64], fill=theme.DANGER if error else DIM
            )
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    def _start_hotkey(self) -> bool:
        self._stop_hotkey()
        hotkey = GlobalHotkey(self.config.audio.stop_hotkey, self._hotkey_fired)
        if hotkey.start():
            self._hotkey = hotkey
            return True
        self._set_status(i18n.t("hotkey_failed"), error=True)
        return False

    def _stop_hotkey(self) -> None:
        hotkey = self._hotkey
        self._hotkey = None
        if hotkey is not None:
            hotkey.stop()

    def _hotkey_fired(self) -> None:
        self._hotkey_actions.put("stop")

    def _local_stop(self, _event=None) -> str:
        self._stop_adhan()
        return "break"

    def _stop_adhan(self) -> None:
        self.audio.stop()
        self._set_status(i18n.t("adhan_stopped"))

    # ------------------------------------------------------------------ #
    def _toggle_reminders(self) -> None:
        self.config.reminders.enabled = not self.config.reminders.enabled
        save_config(self.config, self.config_path)
        self.refresh()
        if self.tray is not None:
            self.tray.set_paused(not self.config.reminders.enabled)
        self._set_status(
            i18n.t("notifications_on")
            if self.config.reminders.enabled
            else i18n.t("notifications_off")
        )

    def open_settings(self) -> None:
        if self.settings_window is not None and self.settings_window.winfo_exists():
            self.settings_window.lift()
            self.settings_window.focus_force()
            return
        self.settings_window = SettingsWindow(self)

    def apply_settings(self) -> None:
        self.audio.set_volume(self.config.audio.volume)
        self.engine = PrayerEngine(self.config.location, self.config.times)
        self.reminders = ReminderEngine(self.config, self.engine)
        if self.tray is not None:
            self.tray.set_paused(not self.config.reminders.enabled)
        self._start_hotkey()
        self.refresh()

    # ------------------------------------------------------------------ #
    def hide_window(self) -> None:
        if self.tray is not None:
            self.withdraw()
            self._set_status(i18n.t("tray_hint"))
        else:
            self.iconify()

    def show_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def _on_close(self) -> None:
        if self.config.ui.keep_in_tray and self.tray is not None:
            self.hide_window()
        else:
            self.quit_app()

    # ------------------------------------------------------------------ #
    # التحديث التلقائي من GitHub Releases (نفس المصدر لكل المنصات)
    # ------------------------------------------------------------------ #
    def _update_platform(self) -> str:
        if sys.platform.startswith("win"):
            return "windows"
        if sys.platform.startswith("linux"):
            return "linux"
        return sys.platform

    def _check_update(self) -> None:
        def worker() -> None:
            try:
                info = updater.fetch_latest(self._update_platform())
            except Exception:
                info = None
            if info is not None:
                self.after(0, lambda: self._offer_update(info))

        threading.Thread(target=worker, daemon=True).start()

    def _offer_update(self, info) -> None:
        if self._closing or getattr(self, "_update_offered", False):
            return
        self._update_offered = True
        self._set_status(f"{i18n.t('update_available')}: {info.version}")
        from tkinter import messagebox

        parent = self if self.winfo_viewable() else None
        try:
            accepted = messagebox.askyesno(
                i18n.t("update_available"),
                f"{i18n.t('update_prompt')}\n\n{info.version}",
                parent=parent,
            )
        except Exception:
            accepted = False
        if not accepted:
            return
        self._set_status(i18n.t("update_downloading"))

        def worker() -> None:
            try:
                from ..constants import app_data_dir

                dest = app_data_dir() / "updates" / info.asset_name
                updater.download(info.asset_url, dest)
                self.after(0, lambda: self._apply_update(info, dest))
            except Exception:
                self.after(
                    0, lambda: self._set_status(i18n.t("update_failed"), error=True)
                )

        threading.Thread(target=worker, daemon=True).start()

    def _apply_update(self, info, downloaded: Path) -> None:
        try:
            if not getattr(sys, "frozen", False):
                # وضع المصدر (تشغيل من بايثون): لا استبدال ذاتي — افتح صفحة الإصدار
                import webbrowser

                webbrowser.open(
                    f"https://github.com/FZA3HA/Salaty/releases/tag/{info.tag}"
                )
                return
            self._set_status(i18n.t("update_restarting"))
            if sys.platform.startswith("win"):
                import shlex

                current_exe = Path(sys.executable)
                helper = downloaded.parent / "apply_update.bat"
                args = shlex.join(sys.argv[1:])
                helper.write_text(
                    "@echo off\r\n"
                    "timeout /t 2 /nobreak >nul\r\n"
                    f'copy /y "{downloaded}" "{current_exe}" >nul\r\n'
                    f'start "" "{current_exe}" {args}\r\n',
                    encoding="utf-8",
                )
                subprocess.Popen(
                    [str(helper)],
                    creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
                )
                self.after(300, self.quit_app)
            elif sys.platform.startswith("linux"):
                import tarfile

                staging = downloaded.parent / "extracted"
                staging.mkdir(parents=True, exist_ok=True)
                with tarfile.open(downloaded) as tar:
                    tar.extractall(staging)
                staged_copy = Path(sys.executable + ".new")
                shutil.copy2(staging / "Salaty", staged_copy)
                staged_copy.chmod(0o755)
                os.replace(staged_copy, sys.executable)
                self.after(600, self._restart_self)
            else:
                import webbrowser

                webbrowser.open(
                    f"https://github.com/FZA3HA/Salaty/releases/tag/{info.tag}"
                )
        except Exception:
            self._set_status(i18n.t("update_failed"), error=True)

    def _restart_self(self) -> None:
        try:
            os.execv(sys.executable, [sys.executable] + sys.argv[1:])
        except Exception:
            pass

    def quit_app(self) -> None:
        if self._closing:
            return
        self._closing = True
        if self._tick_job is not None:
            try:
                self.after_cancel(self._tick_job)
            except Exception:
                pass
            self._tick_job = None
        self.audio.stop()
        self._stop_hotkey()
        if self.adhan_screen is not None:
            try:
                self.adhan_screen.close()
            except Exception:
                pass
            self.adhan_screen = None
        try:
            save_config(self.config, self.config_path)
        except Exception:
            pass
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        self.destroy()

    def activate_existing(self) -> bool:
        return activate(self.title())
