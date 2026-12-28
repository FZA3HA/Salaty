"""إعدادات التطبيق وحفظها محلياً."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .constants import (
    OBLIGATORY_KEYS,
    app_data_dir,
)

CONFIG_FILENAME = "config.json"
DEFAULT_LATITUDE = 30.0444
DEFAULT_LONGITUDE = 31.2357
DEFAULT_TIMEZONE = "Africa/Cairo"


def config_path(argv: list[str] | None = None) -> Path:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--config" in args:
        index = args.index("--config")
        if index + 1 < len(args):
            return Path(args[index + 1]).expanduser()
    override = os.environ.get("SALATY_CONFIG")
    if override:
        return Path(override).expanduser()
    return app_data_dir() / CONFIG_FILENAME


@dataclass
class LocationSettings:
    latitude: float = DEFAULT_LATITUDE
    longitude: float = DEFAULT_LONGITUDE
    timezone: str = DEFAULT_TIMEZONE
    city: str = "القاهرة"
    country: str = "مصر"
    auto: bool = True
    detected_at: str = ""

    def is_valid(self) -> bool:
        return (
            -90.0 <= float(self.latitude) <= 90.0
            and -180.0 <= float(self.longitude) <= 180.0
            and not (float(self.latitude) == 0.0 and float(self.longitude) == 0.0)
        )

    def label(self) -> str:
        parts = [part for part in (self.city, self.country) if part]
        return " — ".join(parts) if parts else f"{self.latitude:.3f}, {self.longitude:.3f}"

    def zone(self) -> ZoneInfo:
        try:
            return ZoneInfo(self.timezone)
        except Exception:
            return ZoneInfo(DEFAULT_TIMEZONE)


@dataclass
class TimeSettings:
    offset_fajr: int = 0
    offset_sunrise: int = 0
    offset_dhuhr: int = 0
    offset_asr: int = 0
    offset_maghrib: int = 0
    offset_isha: int = 0

    def for_key(self, key: str) -> int:
        return int(getattr(self, f"offset_{key}", 0) or 0)


@dataclass
class ReminderSettings:
    enabled: bool = True
    pre_minutes: int = 10
    iqama_fajr: int = 20
    iqama_dhuhr: int = 15
    iqama_asr: int = 15
    iqama_maghrib: int = 5
    iqama_isha: int = 15
    # إعدادات مستقلة لكل صلاة: التفعيل ودقائق التنبيه القبلي الخاص بها.
    notify_fajr: bool = True
    notify_dhuhr: bool = True
    notify_asr: bool = True
    notify_maghrib: bool = True
    notify_isha: bool = True
    pre_fajr: int = 10
    pre_dhuhr: int = 10
    pre_asr: int = 10
    pre_maghrib: int = 10
    pre_isha: int = 10
    # دقائق التنبيه قبل صلاة الجمعة (يوم الجمعة فقط) — ‎-1‎ يعني اتبع ظهر العادي
    pre_jumuah: int = -1
    missed_first_minutes: int = 15
    missed_second_minutes: int = 30
    snooze_minutes: int = 10
    catchup_minutes: int = 120
    salawat_enabled: bool = True
    salawat_interval_minutes: int = 30
    salawat_start: bool = False

    def iqama_for(self, key: str) -> int:
        return max(0, int(getattr(self, f"iqama_{key}", 0) or 0))

    def pre_for(self, key: str, moment=None) -> int:
        # يوم الجمعة: لصلاة الجمعة تذكير قبلي خاص يحدده المستخدم (pre_jumuah)
        if key == "dhuhr" and moment is not None:
            try:
                if moment.weekday() == 4 and int(self.pre_jumuah) >= 0:
                    return max(0, min(240, int(self.pre_jumuah)))
            except Exception:
                pass
        return max(0, min(60, int(getattr(self, f"pre_{key}", self.pre_minutes) or 0)))

    def notify_for(self, key: str) -> bool:
        return bool(getattr(self, f"notify_{key}", True))


@dataclass
class AudioSettings:
    volume: int = 80
    fullscreen_volume: int = 30
    duck_in_fullscreen: bool = True
    adhan_file: str = ""
    fajr_file: str = ""
    dua_file: str = ""
    stop_hotkey: str = "Ctrl+H"


@dataclass
class UiSettings:
    language: str = "ar"
    autostart: bool = True
    start_minimized: bool = True
    keep_in_tray: bool = True
    show_seconds: bool = True
    # auto | dark | light — و«حجم الواجهة والخطوط» نسبة تتأقلم مع أي جهاز.
    appearance: str = "auto"
    ui_scale: float = 1.0
    auto_update: bool = True


@dataclass
class AppState:
    """حالة التذكيرات — المفاتيح بالشكل ``YYYY-MM-DD:prayer``."""

    pre: list[str] = field(default_factory=list)
    adhan: list[str] = field(default_factory=list)
    iqama: list[str] = field(default_factory=list)
    missed1: list[str] = field(default_factory=list)
    missed2: list[str] = field(default_factory=list)
    prayed: list[str] = field(default_factory=list)
    snooze: dict[str, str] = field(default_factory=dict)
    salawat_last: str = ""
    salawat_index: int = 0

    def has(self, bucket: str, key: str) -> bool:
        target = getattr(self, bucket, None)
        return isinstance(target, list) and key in target

    def mark(self, bucket: str, key: str) -> None:
        target = getattr(self, bucket, None)
        if isinstance(target, list) and key not in target:
            target.append(key)

    def clear_prayer(self, key: str) -> None:
        for bucket in ("pre", "adhan", "iqama", "missed1", "missed2"):
            target = getattr(self, bucket)
            target[:] = [item for item in target if item != key]
        self.prayed[:] = [item for item in self.prayed if item != key]
        self.snooze.pop(key, None)

    def prune(self, keep_dates: set[str]) -> None:
        for bucket in ("pre", "adhan", "iqama", "missed1", "missed2", "prayed"):
            target = getattr(self, bucket)
            target[:] = [
                item for item in target if item.split(":", 1)[0] in keep_dates
            ]
        self.snooze = {
            key: value
            for key, value in self.snooze.items()
            if key.split(":", 1)[0] in keep_dates
        }


@dataclass
class AppConfig:
    version: int = 2
    location: LocationSettings = field(default_factory=LocationSettings)
    times: TimeSettings = field(default_factory=TimeSettings)
    reminders: ReminderSettings = field(default_factory=ReminderSettings)
    audio: AudioSettings = field(default_factory=AudioSettings)
    ui: UiSettings = field(default_factory=UiSettings)
    state: AppState = field(default_factory=AppState)

    def to_dict(self) -> dict:
        return asdict(self)

    def sanitize(self) -> None:
        if not self.location.is_valid():
            self.location.latitude = DEFAULT_LATITUDE
            self.location.longitude = DEFAULT_LONGITUDE
        try:
            ZoneInfo(self.location.timezone)
        except Exception:
            self.location.timezone = DEFAULT_TIMEZONE
        self.location.latitude = max(-90.0, min(90.0, float(self.location.latitude)))
        self.location.longitude = max(-180.0, min(180.0, float(self.location.longitude)))

        for name in (
            "offset_fajr", "offset_sunrise", "offset_dhuhr",
            "offset_asr", "offset_maghrib", "offset_isha",
        ):
            setattr(self.times, name, max(-30, min(30, int(getattr(self.times, name) or 0))))

        r = self.reminders
        r.pre_minutes = max(0, min(60, int(r.pre_minutes or 0)))
        for key in OBLIGATORY_KEYS:
            field_name = f"iqama_{key}"
            setattr(r, field_name, max(0, min(90, int(getattr(r, field_name) or 0))))
            pre_name = f"pre_{key}"
            setattr(r, pre_name, max(0, min(60, int(getattr(r, pre_name, r.pre_minutes) or 0))))
            notify_name = f"notify_{key}"
            setattr(r, notify_name, bool(getattr(r, notify_name, True)))
        r.pre_jumuah = max(-1, min(240, int(getattr(r, "pre_jumuah", -1) or 0)))
        r.missed_first_minutes = max(1, min(180, int(r.missed_first_minutes or 15)))
        r.missed_second_minutes = max(
            r.missed_first_minutes + 1, min(360, int(r.missed_second_minutes or 30))
        )
        r.snooze_minutes = max(1, min(120, int(r.snooze_minutes or 10)))
        r.catchup_minutes = max(5, min(720, int(r.catchup_minutes or 120)))
        r.salawat_interval_minutes = max(
            5, min(240, int(r.salawat_interval_minutes or 30))
        )

        self.audio.volume = max(0, min(100, int(self.audio.volume or 0)))
        self.audio.fullscreen_volume = max(
            0, min(100, int(self.audio.fullscreen_volume or 0))
        )
        for name in ("adhan_file", "fajr_file", "dua_file"):
            setattr(self.audio, name, str(getattr(self.audio, name) or "").strip())
        try:
            from .hotkey import normalize

            hotkey = normalize(str(self.audio.stop_hotkey or ""))
        except Exception:
            hotkey = ""
        self.audio.stop_hotkey = hotkey or "Ctrl+H"

        self.ui.language = "en" if str(self.ui.language).lower().startswith("en") else "ar"
        appearance = str(self.ui.appearance or "auto").lower()
        self.ui.appearance = appearance if appearance in ("auto", "dark", "light") else "auto"
        try:
            scale = float(self.ui.ui_scale)
        except (TypeError, ValueError):
            scale = 1.0
        self.ui.ui_scale = round(max(0.85, min(1.4, scale)), 2)
        self.ui.auto_update = bool(self.ui.auto_update)
        self.version = 2


@dataclass
class GeoResult:
    latitude: float
    longitude: float
    timezone: str
    city: str
    country: str
    source: str = "online"
    detected_at: str = ""


# --------------------------------------------------------------------------- #
# التحميل والحفظ
# --------------------------------------------------------------------------- #
def _coerce(annotation, value):
    text = str(annotation)
    if "bool" in text:
        return bool(value)
    if "float" in text:
        return float(value)
    if "int" in text:
        return int(value)
    if "list" in text:
        return [str(item) for item in value] if isinstance(value, list) else []
    if "dict" in text:
        if not isinstance(value, dict):
            return {}
        return {str(key): str(item) for key, item in value.items()}
    if "str" in text:
        return "" if value is None else str(value)
    return value


def _fill(cls, data):
    instance = cls()
    if not isinstance(data, dict):
        return instance
    for field_info in fields(cls):
        if field_info.name not in data:
            continue
        try:
            setattr(instance, field_info.name, _coerce(field_info.type, data[field_info.name]))
        except (TypeError, ValueError):
            continue
    return instance


def load(path: Path | None = None) -> AppConfig:
    path = Path(path) if path else config_path()
    if not path.exists():
        config = AppConfig()
        config.sanitize()
        return config
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    config = AppConfig(
        version=int(raw.get("version", 1) or 1),
        location=_fill(LocationSettings, raw.get("location")),
        times=_fill(TimeSettings, raw.get("times")),
        reminders=_fill(ReminderSettings, raw.get("reminders")),
        audio=_fill(AudioSettings, raw.get("audio")),
        ui=_fill(UiSettings, raw.get("ui")),
        state=_fill(AppState, raw.get("state")),
    )
    config.sanitize()
    return config


def save(config: AppConfig, path: Path | None = None) -> bool:
    path = Path(path) if path else config_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(config.to_dict(), ensure_ascii=False, indent=2)
        handle, temp_path = tempfile.mkstemp(
            dir=str(path.parent), prefix=".salaty-", suffix=".tmp"
        )
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(payload)
        os.replace(temp_path, path)
        return True
    except OSError:
        return False


def now_iso(moment: datetime | None = None) -> str:
    return (moment or datetime.now()).isoformat()


def parse_iso(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
