"""التاريخ الهجري (تقويم أم القرى) بصيغة عربية وإنجليزية."""

from __future__ import annotations

from datetime import date

from hijridate import Gregorian

from . import i18n

HIJRI_MONTHS = {
    "ar": (
        "محرم",
        "صفر",
        "ربيع الأول",
        "ربيع الآخر",
        "جمادى الأولى",
        "جمادى الآخرة",
        "رجب",
        "شعبان",
        "رمضان",
        "شوال",
        "ذو القعدة",
        "ذو الحجة",
    ),
    "en": (
        "Muharram",
        "Safar",
        "Rabi' al-Awwal",
        "Rabi' al-Thani",
        "Jumada al-Ula",
        "Jumada al-Akhirah",
        "Rajab",
        "Sha'ban",
        "Ramadan",
        "Shawwal",
        "Dhu al-Qi'dah",
        "Dhu al-Hijjah",
    ),
}


def month_name(index: int) -> str:
    names = HIJRI_MONTHS.get(i18n.language(), HIJRI_MONTHS["ar"])
    return names[(int(index) - 1) % 12]


def format_date(day: date) -> str:
    """مثال: ``30 جمادى الأولى 1448 هـ`` أو ``30 Jumada al-Ula 1448 AH``."""
    try:
        hijri = Gregorian(int(day.year), int(day.month), int(day.day)).to_hijri()
    except Exception:
        return ""
    month = month_name(hijri.month)
    if i18n.language() == "en":
        return f"{hijri.day} {month} {hijri.year} AH"
    return i18n.localize_digits(f"{hijri.day} {month} {hijri.year} هـ")
