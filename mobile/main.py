"""صلاتي — تطبيق الموبايل (Kivy/Android) يشارك نفس محرك المواقيت مع الديسكتوب.

التشغيل للمعاينة على جهاز التطوير:
    pip install -r mobile/requirements.txt
    python mobile/main.py

بناء APK: راجع mobile/buildozer.spec و CROSS_PLATFORM.md
(أو شغّل Workflow ‏«Build Android APK» من GitHub Actions).
"""

from __future__ import annotations

import faulthandler
import os
import sys
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# التقط مكان التعليق إن علّق التطبيق قبل أول إطار (يُلغى بعد نجاح بناء الواجهة)
try:
    faulthandler.enable()
    _fh_file = open(Path(__file__).resolve().parent / "faulthandler.log", "ab", buffering=0)
    faulthandler.dump_traceback_later(12, repeat=False, file=_fh_file)
except Exception:
    pass

# مزود PIL ضروري لتشكيل العربية على الديسكتوب؛ على أندرويد SDL2 أثبت ولا يعلّق،
# والتشكيل العربي يتم يدوياً بـ _shape أدناه في الحالتين.
if not sys.platform.startswith("android"):
    os.environ.setdefault("KIVY_TEXT", "pil")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent


def _stage_log(message: str) -> None:
    """سجل مراحل التشغيل في مجلد التطبيق الداخلي (للتشخيص عبر ADB)."""
    try:
        path = Path(__file__).resolve().parent / "salaty_stage.log"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(message + "\n")
    except Exception:
        pass


_stage_log("module start")

try:
    from kivy.app import App
    from kivy.clock import Clock
    from kivy.core.window import Window
    from kivy.graphics import Color, RoundedRectangle
    from kivy.uix.image import Image as KivyImage
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.button import Button
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.textinput import TextInput
except Exception:  # pragma: no cover
    print("Kivy is not installed. Run: pip install -r mobile/requirements.txt")
    raise SystemExit(0)

_stage_log("kivy imports done")

from app import config as config_module
from app import i18n, updater
from app.hijri import format_date as hijri_date
from app.constants import assets_dir
from app.prayer_times import PrayerEngine

_stage_log("app imports done")

BG = (0.043, 0.051, 0.067, 1)
SURFACE = (0.07, 0.082, 0.106, 1)
GOLD = (0.902, 0.745, 0.471, 1)
GOLD_DIM = (0.165, 0.133, 0.078, 1)
WHITE = (0.953, 0.961, 0.973, 1)
MUTED = (0.651, 0.686, 0.745, 1)

_FONT_NAME = None
for _font_dir in (HERE / "fonts", ROOT / "assets" / "fonts"):
    _regular = _font_dir / "Amiri-Regular.ttf"
    _bold = _font_dir / "Amiri-Bold.ttf"
    if not _regular.is_file():
        _regular = _font_dir / "Tajawal-Regular.ttf"
        _bold = _font_dir / "Tajawal-Bold.ttf"
    if not _regular.is_file():
        continue
    try:
        from PIL import ImageFont

        ImageFont.truetype(str(_regular), 20)  # تحقق أن الخط يُحمَّل فعلاً قبل التسجيل
        from kivy.core.text import LabelBase

        LabelBase.register(
            name="Amiri" if "Amiri" in _regular.name else "Tajawal",
            fn_regular=str(_regular),
            fn_bold=str(_bold) if _bold.is_file() else str(_regular),
        )
        _FONT_NAME = "Amiri" if "Amiri" in _regular.name else "Tajawal"
    except Exception:
        _FONT_NAME = None
    break


try:
    from arabic_reshaper import ArabicReshaper
    from bidi.algorithm import get_display

    _RESHAPER = ArabicReshaper(
        configuration={"delete_harakat": False, "support_ligatures": True, "RIAL": False}
    )
except Exception:  # pragma: no cover
    _RESHAPER = None


def _shape(text) -> str:
    """تشكيل عربي + ترتيب بصري — مزود PIL في Kivy لا يفعل ذلك بنفسه بدون raqm."""
    if not text:
        return ""
    text = str(text).replace("\u200e", "").replace("\u200f", "")  # noqa: PLE2502
    if _RESHAPER is None:
        return text
    try:
        return get_display(_RESHAPER.reshape(text))
    except Exception:
        return text


def _label(text, size=18, color=WHITE, bold=False, halign="center", height=None):
    kwargs = {
        "text": _shape(text),
        "font_size": size,
        "color": color,
        "halign": halign,
        "valign": "middle",
        "size_hint_y": None,
        "height": height or size * 1.7,
    }
    if _FONT_NAME:
        kwargs["font_name"] = _FONT_NAME
        kwargs["bold"] = bold
    return Label(**kwargs)


def _rounded_bg(widget, color):
    with widget.canvas.before:
        Color(*color)
        rect = RoundedRectangle(radius=[14])

    def _sync(instance, *args):
        rect.size = instance.size
        rect.pos = instance.pos

    widget.bind(size=_sync, pos=_sync)
    return widget


class SalatyMobileApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        _stage_log("app init")
        self._cfg = None
        self._engine = None
        self._config_file = None
        self._countdown_label = None
        self._next_label = None
        self._times_box = None
        self._today_key = None
        self._next_key = None
        self._status_label = None
        self._update_btn = None
        self._footer = None
        self._pending_update = None
        self._inputs = {}

    # ------------------------------------------------------------------ #
    def build(self):
        self.title = "Salaty"
        self._startup_log("build start")
        try:
            Window.clearcolor = BG
            Window.size = (420, 820)  # للمعاينة على الديسكتوب؛ على أندرويد ملء الشاشة
        except Exception:
            pass
        self._config_file = Path(self.user_data_dir) / "config.json"
        self._cfg = config_module.load(self._config_file)
        self._apply_language(self._cfg.ui.language)
        try:
            self._engine = PrayerEngine(self._cfg.location, self._cfg.times)
        except Exception:
            self._engine = None
        self._startup_log("config+engine ok")
        try:
            root = self._build_root()
        except Exception as exc:  # لا نغلق أبداً عند الفتح — شاشة احتياطية تعرض الخطأ
            self._startup_log(f"build_root failed: {exc!r}")
            return self._fallback_root(exc)
        self._startup_log("root built")
        try:
            faulthandler.cancel_dump_traceback_later()
        except Exception:
            pass
        Clock.schedule_interval(self._refresh, 1.0)
        if self._cfg.ui.auto_update:
            threading.Thread(target=self._check_update_mobile, daemon=True).start()
        return root

    def _startup_log(self, message: str) -> None:
        _stage_log(message)
        try:
            path = Path(self.user_data_dir) / "startup.log"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(f"{datetime.now().isoformat()} {message}\n")
        except Exception:
            pass

    def _fallback_root(self, error: Exception):
        box = BoxLayout(orientation="vertical", padding=24, spacing=12)
        box.add_widget(
            Label(text="صلاتي", font_size=36, color=GOLD, size_hint_y=None, height=64)
        )
        box.add_widget(
            Label(
                text=f"حدث خطأ أثناء التشغيل:\n{error}",
                font_size=16,
                color=WHITE,
                size_hint_y=None,
                height=110,
            )
        )
        box.add_widget(
            Label(
                text="Created by FZA3HA",
                font_size=17,
                color=GOLD,
                size_hint_y=None,
                height=44,
            )
        )
        return box

    def _apply_language(self, language: str) -> None:
        self._cfg.ui.language = "en" if str(language).startswith("en") else "ar"
        i18n.set_language(self._cfg.ui.language)

    def _save(self) -> None:
        try:
            config_module.save(self._cfg, self._config_file)
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    def _build_root(self):
        rtl = i18n.is_rtl()
        content = BoxLayout(orientation="vertical", padding=18, spacing=12, size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        logo_path = assets_dir() / "img" / "emblem.png"
        if logo_path.is_file():
            content.add_widget(
                KivyImage(
                    source=str(logo_path),
                    size_hint_y=None,
                    height=84,
                    allow_stretch=True,
                    keep_ratio=True,
                )
            )
        content.add_widget(_label(i18n.t("app_name"), 36, GOLD))
        now = self._engine.now()
        gregorian = self._gregorian_text(now)
        hijri = hijri_date(now.date())
        if rtl and hijri:
            hijri = "\u200f" + hijri
        content.add_widget(_label(gregorian, 16, MUTED, height=38))
        if hijri:
            content.add_widget(_label(hijri, 16, GOLD, height=38))

        card = BoxLayout(orientation="vertical", padding=20, spacing=4, size_hint_y=None, height=226)
        _rounded_bg(card, SURFACE)
        card.add_widget(_label(i18n.t("next_prayer"), 15, GOLD, height=36))
        self._next_label = _label("—", 42, GOLD)
        card.add_widget(self._next_label)
        self._countdown_label = _label("--:--:--", 40, WHITE)
        card.add_widget(self._countdown_label)
        self._adhan_label = _label("—", 17, MUTED)
        card.add_widget(self._adhan_label)
        content.add_widget(card)

        content.add_widget(_label(i18n.t("today"), 22, WHITE, halign="right" if rtl else "left"))
        self._times_box = BoxLayout(orientation="vertical", spacing=6, size_hint_y=None)
        self._times_box.bind(minimum_height=self._times_box.setter("height"))
        content.add_widget(self._times_box)
        self._rebuild_times()

        content.add_widget(_label(i18n.t("tab_location"), 22, WHITE, halign="right" if rtl else "left"))
        grid = GridLayout(cols=2, spacing=8, size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        fields = (
            ("city", self._cfg.location.city),
            ("country", self._cfg.location.country),
            ("latitude", f"{self._cfg.location.latitude:.5f}"),
            ("longitude", f"{self._cfg.location.longitude:.5f}"),
            ("timezone", self._cfg.location.timezone),
        )
        self._inputs = {}
        for key, value in fields:
            grid.add_widget(_label(i18n.t(key), 15, MUTED, halign="right" if rtl else "left", height=40))
            field_kwargs = {
                "text": _shape(value),
                "multiline": False,
                "size_hint_y": None,
                "height": 44,
                "font_size": 17,
                "background_color": (0.094, 0.11, 0.141, 1),
                "foreground_color": WHITE,
                "cursor_color": GOLD,
            }
            if _FONT_NAME:
                field_kwargs["font_name"] = _FONT_NAME
            field = TextInput(**field_kwargs)
            self._inputs[key] = field
            grid.add_widget(field)
        content.add_widget(grid)

        buttons = BoxLayout(orientation="horizontal", spacing=10, size_hint_y=None, height=48)
        apply_btn = Button(
            text=_shape(i18n.t("save")),
            font_size=17,
            background_color=GOLD,
            color=(0.1, 0.078, 0.031, 1),
            size_hint=(None, None),
            size=(170, 48),
        )
        apply_btn.bind(on_press=self._on_apply)
        lang_btn = Button(
            text=_shape("English" if rtl else "العربية"),
            font_size=16,
            background_color=SURFACE,
            color=WHITE,
            size_hint=(None, None),
            size=(150, 48),
        )
        lang_btn.bind(on_press=self._on_toggle_language)
        buttons.add_widget(apply_btn)
        buttons.add_widget(lang_btn)
        content.add_widget(buttons)

        self._status_label = _label("", 14, MUTED)
        content.add_widget(self._status_label)

        # فوتر براندنج ثابت تحت المحتوى (لا يحتاج تمريراً لرؤيته)
        footer = BoxLayout(
            orientation="vertical", spacing=2, padding=(10, 8), size_hint_y=None, height=132
        )
        _rounded_bg(footer, SURFACE)
        self._footer = footer
        self._update_btn = Button(
            text=_shape(i18n.t("update_available")),
            font_size=15,
            background_color=GOLD,
            color=(0.1, 0.078, 0.031, 1),
            size_hint_y=None,
            height=0,
            opacity=0,
            disabled=True,
        )
        self._update_btn.bind(on_press=self._on_update_pressed)
        footer.add_widget(self._update_btn)
        footer.add_widget(_label("Created by FZA3HA", 17, GOLD))
        footer.add_widget(_label("FZA3HA — Software Engineer", 13, MUTED))
        links = BoxLayout(orientation="horizontal", spacing=8, size_hint_y=None, height=40)
        for text, url in (
            ("Portfolio", "https://fza3ha.github.io/"),
            ("GitHub", "https://github.com/FZA3HA"),
            ("Email", "mailto:fza3ha10@gmail.com"),
        ):
            btn = Button(
                text=text,
                font_size=13,
                background_color=(0.094, 0.11, 0.141, 1),
                color=WHITE,
                size_hint_y=None,
                height=40,
            )
            btn.bind(on_press=lambda _b, u=url: webbrowser.open(u))
            links.add_widget(btn)
        footer.add_widget(links)
        footer.add_widget(_label("WhatsApp: @fza_3_haa", 12, MUTED))

        scroll = ScrollView()
        scroll.add_widget(content)
        outer = BoxLayout(orientation="vertical")
        outer.add_widget(scroll)
        outer.add_widget(footer)
        self._refresh()
        return outer

    def _check_update_mobile(self) -> None:
        try:
            info = updater.fetch_latest("android")
        except Exception:
            info = None
        if info is not None:
            Clock.schedule_once(lambda _dt: self._show_update(info), 0)

    def _show_update(self, info) -> None:
        if self._update_btn is None:
            return
        self._pending_update = info
        self._update_btn.text = _shape(
            f"{i18n.t('update_available')}: {info.version}"
        )
        self._update_btn.height = 44
        self._update_btn.opacity = 1
        self._update_btn.disabled = False
        if self._footer is not None:
            self._footer.height = 184

    def _on_update_pressed(self, _button) -> None:
        info = self._pending_update
        if info is not None:
            webbrowser.open(info.asset_url)

    def _gregorian_text(self, moment: datetime) -> str:
        short = not i18n.is_rtl()
        separator = "،" if i18n.is_rtl() else ","
        return i18n.localize_digits(
            f"{i18n.weekday_name(moment.weekday(), short)}{separator} {moment.day} "
            f"{i18n.month_name(moment.month - 1, short)} {moment.year}"
        )

    def _rebuild_times(self) -> None:
        if self._times_box is None or self._engine is None:
            return
        self._times_box.clear_widgets()
        now = self._engine.now()
        today = self._engine.today()
        self._today_key = today.day.isoformat()
        nxt = self._engine.next_prayer(now)
        self._next_key = nxt.slot.key if nxt and not nxt.is_tomorrow else None
        rtl = i18n.is_rtl()
        for slot in today.slots:
            row = BoxLayout(orientation="horizontal", padding=(12, 4), spacing=8, size_hint_y=None, height=46)
            if slot.key == self._next_key:
                _rounded_bg(row, GOLD_DIM)
            name_kw = {"halign": "right" if rtl else "left"}
            row.add_widget(_label(slot.name, 19, GOLD if slot.key == self._next_key else WHITE, **name_kw))
            time_lbl = _label(slot.format("12"), 19, GOLD if slot.key == self._next_key else WHITE, halign="left" if rtl else "right")
            time_lbl.size_hint_x = 0.55
            row.add_widget(time_lbl)
            self._times_box.add_widget(row)

    # ------------------------------------------------------------------ #
    def _refresh(self, *_args) -> None:
        if self._engine is None or self._countdown_label is None:
            return
        try:
            now = self._engine.now()
            nxt = self._engine.next_prayer(now)
            if nxt is None:
                return
            key = nxt.slot.key if not nxt.is_tomorrow else None
            if now.date().isoformat() != self._today_key or key != self._next_key:
                self._rebuild_times()
            self._next_label.text = _shape(nxt.slot.name)
            self._countdown_label.text = _shape(nxt.countdown(self._cfg.ui.show_seconds))
            self._adhan_label.text = _shape(
                f"{i18n.t('adhan_at')}  ·  {nxt.slot.format('12')}"
            )
        except Exception:
            pass

    def _set_status(self, text: str) -> None:
        if self._status_label is not None:
            self._status_label.text = _shape(text)

    def _on_apply(self, _button) -> None:
        try:
            lat = float(self._inputs["latitude"].text.strip())
            lon = float(self._inputs["longitude"].text.strip())
        except (TypeError, ValueError):
            self._set_status(i18n.t("latitude") + " / " + i18n.t("longitude"))
            return
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            self._set_status(i18n.t("error"))
            return
        zone = self._inputs["timezone"].text.strip()
        try:
            ZoneInfo(zone)
        except (ZoneInfoNotFoundError, ValueError, KeyError):
            self._set_status(i18n.t("timezone"))
            return
        loc = self._cfg.location
        loc.latitude, loc.longitude, loc.timezone = lat, lon, zone
        loc.city = self._inputs["city"].text.strip()
        loc.country = self._inputs["country"].text.strip()
        self._cfg.sanitize()
        self._save()
        self._engine = PrayerEngine(self._cfg.location, self._cfg.times)
        self._rebuild_times()
        self._refresh()
        self._set_status(i18n.t("saved"))

    def _on_toggle_language(self, _button) -> None:
        self._apply_language("en" if self._cfg.ui.language == "ar" else "ar")
        self._cfg.sanitize()
        self._save()
        # إعادة بناء الشاشة كاملة باللغة الجديدة
        Window.clear_widgets()
        Window.add_widget(self._build_root())


if __name__ == "__main__":
    SalatyMobileApp().run()
