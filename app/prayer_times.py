"""حساب مواقيت الصلاة بطريقة الهيئة المصرية العامة للمساحة — محلياً."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from adhanpy.calculation.CalculationMethod import CalculationMethod
from adhanpy.calculation.CalculationParameters import CalculationParameters
from adhanpy.calculation.HighLatitudeRule import HighLatitudeRule
from adhanpy.calculation.Madhab import Madhab
from adhanpy.PrayerTimes import PrayerTimes

from . import i18n as _i18n
from .constants import OBLIGATORY_KEYS, PRAYER_KEYS
from .i18n import language, prayer_name

METHOD_NAME_AR = "الهيئة المصرية العامة للمساحة"
METHOD_NAME_EN = "Egyptian General Authority of Survey"


@dataclass(frozen=True)
class PrayerSlot:
    key: str
    time: datetime

    @property
    def name(self) -> str:
        return _i18n.prayer_name_for(self.key, self.time)

    def format(self, hour_format: str = "12") -> str:
        return format_clock(self.time, hour_format)


@dataclass(frozen=True)
class DayTimes:
    day: date
    slots: tuple[PrayerSlot, ...]

    def get(self, key: str) -> PrayerSlot | None:
        for slot in self.slots:
            if slot.key == key:
                return slot
        return None

    @property
    def obligatory(self) -> tuple[PrayerSlot, ...]:
        return tuple(slot for slot in self.slots if slot.key in OBLIGATORY_KEYS)


def format_clock(moment: datetime, hour_format: str = "12") -> str:
    if hour_format == "24":
        return moment.strftime("%H:%M")
    hour = moment.hour % 12 or 12
    if language() == "en":
        suffix = "AM" if moment.hour < 12 else "PM"
    else:
        suffix = "ص" if moment.hour < 12 else "م"
    prefix = "\u200e" if language() == "ar" else ""
    return _i18n.localize_digits(f"{prefix}{hour}:{moment.minute:02d} {suffix}")


def qibla_bearing(latitude: float, longitude: float) -> float:
    """اتجاه القبلة بالدرجات من الشمال."""
    kaaba_lat, kaaba_lon = 21.4225, 39.8262
    phi1 = math.radians(float(latitude))
    phi2 = math.radians(kaaba_lat)
    delta = math.radians(kaaba_lon - float(longitude))
    x = math.sin(delta) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(delta)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def _parameters() -> CalculationParameters:
    params = CalculationParameters(method=CalculationMethod.EGYPTIAN)
    params.madhab = Madhab.SHAFI
    params.high_latitude_rule = HighLatitudeRule.MIDDLE_OF_THE_NIGHT
    return params


class PrayerEngine:
    """محرك المواقيت مع ذاكرة مؤقتة لكل يوم."""

    def __init__(self, location, times) -> None:
        self.location = location
        self.settings = times
        self._tz = location.zone()
        self._params = _parameters()
        self._cache: dict[date, DayTimes] = {}

    # ------------------------------------------------------------------ #
    def now(self) -> datetime:
        return datetime.now(tz=self._tz)

    def zone(self):
        return self._tz

    def day(self, day: date) -> DayTimes:
        cached = self._cache.get(day)
        if cached is not None:
            return cached

        raw = PrayerTimes(
            (float(self.location.latitude), float(self.location.longitude)),
            day,
            calculation_parameters=self._params,
            time_zone=self._tz,
        )
        slots: list[PrayerSlot] = []
        for key in PRAYER_KEYS:
            moment = getattr(raw, key, None)
            if moment is None:
                continue
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=self._tz)
            moment = moment.astimezone(self._tz) + timedelta(
                minutes=self.settings.for_key(key)
            )
            slots.append(PrayerSlot(key=key, time=moment))
        result = DayTimes(day=day, slots=tuple(slots))
        self._cache[day] = result
        if len(self._cache) > 4:
            self._cache.pop(min(self._cache), None)
        return result

    def today(self) -> DayTimes:
        return self.day(self.now().date())

    def invalidate(self) -> None:
        self._cache.clear()
        self._tz = self.location.zone()

    # ------------------------------------------------------------------ #
    def next_prayer(self, now: datetime | None = None):
        moment = now or self.now()
        today = self.day(moment.date())
        upcoming = next((slot for slot in today.obligatory if slot.time > moment), None)
        previous = None
        for slot in today.obligatory:
            if slot.time <= moment:
                previous = slot
        is_tomorrow = False
        if upcoming is None:
            tomorrow = self.day(moment.date() + timedelta(days=1)).get("fajr")
            if tomorrow is None:
                return None
            upcoming = tomorrow
            is_tomorrow = True
            previous = today.obligatory[-1] if today.obligatory else None

        remaining = upcoming.time - moment
        span = 1.0
        if previous is not None and previous.time < upcoming.time:
            span = (upcoming.time - previous.time).total_seconds()
        elapsed = (moment - previous.time).total_seconds() if previous else 0.0
        progress = 0.0 if span <= 0 else max(0.0, min(1.0, elapsed / span))
        return NextPrayer(
            slot=upcoming,
            remaining=remaining,
            previous=previous,
            is_tomorrow=is_tomorrow,
            progress=progress,
        )

    def current_prayer(self, now: datetime | None = None) -> PrayerSlot | None:
        moment = now or self.now()
        current = None
        for slot in self.day(moment.date()).obligatory:
            if slot.time <= moment:
                current = slot
        if current is None:
            yesterday = self.day(moment.date() - timedelta(days=1)).get("isha")
            if yesterday is not None:
                current = yesterday
        return current

    def relevant_days(self, now: datetime | None = None) -> list[DayTimes]:
        moment = now or self.now()
        days = [self.day(moment.date())]
        if moment.hour < 4:
            days.insert(0, self.day(moment.date() - timedelta(days=1)))
        return days


@dataclass(frozen=True)
class NextPrayer:
    slot: PrayerSlot
    remaining: timedelta
    previous: PrayerSlot | None
    is_tomorrow: bool
    progress: float

    @property
    def total_seconds(self) -> int:
        return max(0, int(self.remaining.total_seconds()))

    def countdown(self, show_seconds: bool = True) -> str:
        seconds = self.total_seconds
        hours, rest = divmod(seconds, 3600)
        minutes, secs = divmod(rest, 60)
        if show_seconds:
            text = f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            text = f"{hours:02d}:{minutes:02d}"
        return _i18n.localize_digits(text)
