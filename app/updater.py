"""التحديث التلقائي: فحص أحدث Release على GitHub ومقارنة النسخة الحالية بها.

مصدر الحقيقة الواحد لكل المنصات هو GitHub Releases الخاصة بـ FZA3HA/Salaty —
أي تاج جديد هناك يصل لكل النسخ (ديسكتوب وأندرويد) عند أول تشغيل تالٍ.
"""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .constants import APP_VERSION

REPO = "FZA3HA/Salaty"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
USER_AGENT = "Salaty-Updater"


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    tag: str
    notes: str
    asset_name: str
    asset_url: str


def parse_version(text: str) -> tuple[int, ...]:
    parts = []
    for chunk in str(text).strip().lstrip("vV").split("."):
        digits = re.match(r"\d+", chunk)
        parts.append(int(digits.group()) if digits else 0)
    return tuple(parts) or (0,)


def is_newer(latest: str, current: str) -> bool:
    a, b = parse_version(latest), parse_version(current)
    width = max(len(a), len(b))
    a += (0,) * (width - len(a))
    b += (0,) * (width - len(b))
    return a > b


def _asset_for(platform: str, assets: list) -> dict | None:
    for asset in assets or []:
        name = str(asset.get("name", ""))
        lower = name.lower()
        if platform == "windows" and "windows" in lower and lower.endswith(".exe"):
            return asset
        if platform == "linux" and "linux" in lower and lower.endswith(".tar.gz"):
            return asset
        if platform == "android" and "android" in lower and lower.endswith(".apk"):
            return asset
    return None


def fetch_latest(platform: str, current_version: str = APP_VERSION) -> UpdateInfo | None:
    """يجلب أحدث Release مستقرة ويعيد معلومات التحديث إن وُجدت نسخة أحدث ملائمة للمنصة."""
    request = urllib.request.Request(API_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))
    tag = str(data.get("tag_name") or "")
    version = tag.lstrip("vV")
    if not version or not is_newer(version, current_version):
        return None
    asset = _asset_for(platform, data.get("assets") or [])
    if asset is None:
        return None
    return UpdateInfo(
        version=version,
        tag=tag,
        notes=str(data.get("body") or "")[:600],
        asset_name=str(asset.get("name")),
        asset_url=str(asset.get("browser_download_url") or ""),
    )


def download(url: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response, open(
        destination, "wb"
    ) as handle:
        while True:
            chunk = response.read(1024 * 256)
            if not chunk:
                break
            handle.write(chunk)
    return destination
