"""ثوابت التطبيق ومسارات الملفات."""

from __future__ import annotations

import sys
from pathlib import Path

APP_NAME = "Salaty"
APP_TITLE_AR = "صلاتي"
APP_TITLE_EN = "Salaty"
APP_VERSION = "2.2.22"
APP_ID = "Salaty.PrayerTimes"
AUTHOR = "fza3ha"
CONTACT_EMAIL = "fza3ha10@gmail.com"

PRAYER_KEYS = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
OBLIGATORY_KEYS = ("fajr", "dhuhr", "asr", "maghrib", "isha")

PRAYER_NAMES = {
    "ar": {
        "fajr": "الفجر",
        "sunrise": "الشروق",
        "dhuhr": "الظهر",
        "asr": "العصر",
        "maghrib": "المغرب",
        "isha": "العشاء",
    },
    "en": {
        "fajr": "Fajr",
        "sunrise": "Sunrise",
        "dhuhr": "Dhuhr",
        "asr": "Asr",
        "maghrib": "Maghrib",
        "isha": "Isha",
    },
}

WEEKDAYS = {
    "ar": ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"),
    "en": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
}

MONTHS = {
    "ar": (
        "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
        "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
    ),
    "en": (
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ),
}


def app_data_dir() -> Path:
    """مجلد بيانات المستخدم القابل للكتابة."""
    if sys.platform.startswith("win"):
        base = Path.home() / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".config"
    return base / APP_NAME


def resource_dir() -> Path:
    """مجلد الموارد، متوافق مع PyInstaller onefile."""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle)
    return Path(__file__).resolve().parent.parent


def assets_dir() -> Path:
    return resource_dir() / "assets"


def user_audio_dir() -> Path:
    return app_data_dir() / "audio"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))
