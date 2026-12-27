"""لقطات الواجهة الإنجليزية وأنواع النوافذ المنبثقة."""

from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image

from app import config as config_module
from app import i18n
from app.reminders import ReminderEvent
from app.ui.main_window import MainWindow

OUT = ROOT / "tools" / "shots"
OUT.mkdir(exist_ok=True)


class _BMI(ctypes.Structure):
    _fields_ = [
        ("biSize", ctypes.c_uint32),
        ("biWidth", ctypes.c_int32),
        ("biHeight", ctypes.c_int32),
        ("biPlanes", ctypes.c_uint16),
        ("biBitCount", ctypes.c_uint16),
        ("biCompression", ctypes.c_uint32),
        ("biSizeImage", ctypes.c_uint32),
        ("biXPelsPerMeter", ctypes.c_int32),
        ("biYPelsPerMeter", ctypes.c_int32),
        ("biClrUsed", ctypes.c_uint32),
        ("biClrImportant", ctypes.c_uint32),
    ]


def capture(widget, name: str, client_only: bool = True) -> None:
    widget.update()
    try:
        widget.deiconify()
        widget.lift()
    except Exception:
        pass
    time.sleep(0.5)
    widget.update()

    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
    hwnd = user32.GetParent(widget.winfo_id()) or widget.winfo_id()
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetWindowDC(hwnd)
    memory = gdi32.CreateCompatibleDC(hdc)
    bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
    gdi32.SelectObject(memory, bitmap)
    user32.PrintWindow(hwnd, memory, 2)
    info = _BMI()
    info.biSize = ctypes.sizeof(_BMI)
    info.biWidth = width
    info.biHeight = -height
    info.biPlanes = 1
    info.biBitCount = 32
    buffer = ctypes.create_string_buffer(width * height * 4)
    gdi32.GetDIBits(memory, bitmap, 0, height, buffer, ctypes.byref(info), 0)
    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memory)
    user32.ReleaseDC(hwnd, hdc)

    image = Image.frombuffer("RGBA", (width, height), buffer, "raw", "BGRA", 0, 1).convert("RGB")
    if client_only:
        client_w, client_h = widget.winfo_width(), widget.winfo_height()
        border = max(0, (width - client_w) // 2)
        top = max(0, height - client_h - border)
        image = image.crop((border, top, border + client_w, top + client_h))
    image.save(OUT / name)
    print(OUT / name)


def events():
    name = i18n.prayer_name("maghrib")
    clock = "\u200e5:07 م" if i18n.language() == "ar" else "5:07 PM"
    return [
        ReminderEvent(
            kind="pre",
            prayer_key="maghrib",
            key="pre",
            title=i18n.t("pre_title", prayer=name),
            body=i18n.t("pre_body", duration=i18n.minutes_text(10), prayer=name, time=clock),
            clock=clock,
            sound="alert",
        ),
        ReminderEvent(
            kind="iqama",
            prayer_key="maghrib",
            key="iqama",
            title=i18n.t("iqama_title", prayer=name),
            body=i18n.t("iqama_body", prayer=name),
            clock=clock,
        ),
        ReminderEvent(
            kind="catchup",
            prayer_key="maghrib",
            key="catchup",
            title=i18n.t("catchup_title", prayer=name),
            body=i18n.t("catchup_body", time=clock),
            clock=clock,
            actions=True,
            sound="alert",
        ),
        ReminderEvent(
            kind="missed2",
            prayer_key="maghrib",
            key="missed2",
            title=i18n.t("missed2_title", prayer=name),
            body=i18n.t("missed2_body", duration=i18n.minutes_text(31), prayer=name),
            clock=clock,
            actions=True,
            sound="alert",
        ),
    ]


def main() -> None:
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    i18n.set_language(lang)
    cfg = config_module.AppConfig()
    cfg.ui.language = lang
    cfg.sanitize()
    window = MainWindow(cfg, ROOT / "tools" / f"_ui_{lang}.json", first_run=False)
    window.update()
    capture(window, f"main_{lang}.png")

    window.open_settings()
    window.update()
    time.sleep(0.6)
    settings = window.settings_window
    if settings is not None:
        capture(settings, f"settings_{lang}.png")
        for index in range(1, 5):
            settings.tabs.set(settings.tabs._name_list[index])
            settings.update()
            time.sleep(0.25)
            capture(settings, f"settings_{lang}_tab{index}.png")
        settings.destroy()

    names = ("pre", "iqama", "catchup", "missed2")
    for name, event in zip(names, events()):
        window.popup.show_event(
            event,
            on_prayed=lambda key: None,
            on_snooze=lambda key: None,
            snooze_minutes=cfg.reminders.snooze_minutes,
        )
        window.update()
        time.sleep(0.5)
        window.update()
        capture(window.popup, f"popup_{lang}_{name}.png", client_only=False)

    window.quit_app()
    config_file = ROOT / "tools" / f"_ui_{lang}.json"
    if config_file.exists():
        config_file.unlink()


if __name__ == "__main__":
    main()

