"""تحديد الموقع تلقائياً عبر الإنترنت مرة واحدة ثم الحفظ."""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

from .config import GeoResult

USER_AGENT = "Salaty/2.0 (+prayer times app)"
TIMEOUT = 7


def _get_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        payload = response.read().decode("utf-8", "replace")
    data = json.loads(payload)
    return data if isinstance(data, dict) else {}


def _valid_timezone(value: str) -> bool:
    try:
        ZoneInfo(str(value))
        return True
    except Exception:
        return False


def _from_ipwho(data: dict) -> GeoResult | None:
    if not data.get("success", False):
        return None
    zone = (data.get("timezone") or {}).get("id", "")
    if not _valid_timezone(zone):
        return None
    return GeoResult(
        latitude=float(data["latitude"]),
        longitude=float(data["longitude"]),
        timezone=str(zone),
        city=str(data.get("city") or ""),
        country=str(data.get("country") or ""),
        source="ipwho.is",
    )


def _from_ipapi(data: dict) -> GeoResult | None:
    zone = data.get("timezone", "")
    if not _valid_timezone(zone):
        return None
    return GeoResult(
        latitude=float(data["latitude"]),
        longitude=float(data["longitude"]),
        timezone=str(zone),
        city=str(data.get("city") or ""),
        country=str(data.get("country_name") or data.get("country") or ""),
        source="ipapi.co",
    )


def _from_ipapi_co(data: dict) -> GeoResult | None:
    if data.get("status") != "success":
        return None
    zone = data.get("timezone", "")
    if not _valid_timezone(zone):
        return None
    return GeoResult(
        latitude=float(data["lat"]),
        longitude=float(data["lon"]),
        timezone=str(zone),
        city=str(data.get("city") or ""),
        country=str(data.get("country") or ""),
        source="ip-api.com",
    )


PROVIDERS = (
    ("https://ipwho.is/", _from_ipwho),
    ("https://ipapi.co/json/", _from_ipapi),
    ("http://ip-api.com/json/?fields=status,message,country,city,lat,lon,timezone", _from_ipapi_co),
)


def detect() -> GeoResult | None:
    """يحاول عدة خدمات جغرافية. يعيد None عند انقطاع الإنترنت."""
    for url, parser in PROVIDERS:
        try:
            data = _get_json(url)
            result = parser(data)
        except Exception:
            continue
        if result is None:
            continue
        if not (-90 <= result.latitude <= 90 and -180 <= result.longitude <= 180):
            continue
        if result.latitude == 0 and result.longitude == 0:
            continue
        result.detected_at = datetime.now().isoformat(timespec="seconds")
        return result
    return None


def apply(config, result: GeoResult) -> None:
    config.location.latitude = result.latitude
    config.location.longitude = result.longitude
    config.location.timezone = result.timezone
    config.location.city = result.city
    config.location.country = result.country
    config.location.auto = True
    config.location.detected_at = datetime.now().isoformat(timespec="seconds")
    config.sanitize()
