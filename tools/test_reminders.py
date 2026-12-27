"""اختبارات سريعة لمحرك التذكيرات والمواقيت (بدون واجهة)."""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import config as config_module
from app import i18n
from app.prayer_times import PrayerEngine
from app.reminders import ReminderEngine

i18n.set_language("ar")


def fresh():
    cfg = config_module.AppConfig()
    cfg.sanitize()
    engine = PrayerEngine(cfg.location, cfg.times)
    return cfg, engine


def test_sequence() -> None:
    cfg, engine = fresh()
    dhuhr = engine.today().get("dhuhr")
    r = ReminderEngine(cfg, engine)

    pre = dhuhr.time - timedelta(minutes=cfg.reminders.pre_minutes, seconds=-5)
    events = r.poll(pre)
    kinds = [e.kind for e in events]
    assert "pre" in kinds, kinds
    assert not any(e.kind == "adhan" for e in events), kinds

    events = r.poll(dhuhr.time + timedelta(seconds=5))
    assert [e.kind for e in events].count("adhan") == 1, events
    assert r.config.state.has("adhan", r.key_for(dhuhr))

    events = r.poll(dhuhr.time + timedelta(minutes=cfg.reminders.iqama_for("dhuhr"), seconds=5))
    kinds = [e.kind for e in events]
    assert "iqama" in kinds or "missed" in kinds, kinds

    if "missed" not in kinds:
        events = r.poll(dhuhr.time + timedelta(minutes=cfg.reminders.missed_first_minutes, seconds=5))
        assert any(e.kind == "missed" for e in events), events

    r.mark_prayed(r.key_for(dhuhr))
    later = dhuhr.time + timedelta(minutes=cfg.reminders.missed_second_minutes, seconds=5)
    events = r.poll(later)
    assert not any(e.prayer_key == "dhuhr" for e in events), events
    print("sequence ok")


def test_catchup() -> None:
    cfg, engine = fresh()
    isha = engine.today().get("isha")
    r = ReminderEngine(cfg, engine)
    events = r.poll(isha.time + timedelta(minutes=40))
    kinds = [e.kind for e in events]
    assert kinds == ["catchup"], kinds
    assert events[0].prayer_key == "isha", events[0].prayer_key
    print("catchup ok")


def test_salawat() -> None:
    cfg, engine = fresh()
    base = engine.today().get("asr").time
    r = ReminderEngine(cfg, engine)
    r.poll(base)
    events = r.poll(base + timedelta(minutes=cfg.reminders.salawat_interval_minutes + 1))
    assert any(e.kind == "salawat" for e in events), events
    print("salawat ok")


def test_roundtrip() -> None:
    cfg, _ = fresh()
    cfg.location.city = "Test City"
    cfg.reminders.iqama_fajr = 25
    path = Path(__file__).resolve().parent / "_test_config.json"
    assert config_module.save(cfg, path)
    loaded = config_module.load(path)
    assert loaded.location.city == "Test City"
    assert loaded.reminders.iqama_fajr == 25
    path.unlink()
    print("config roundtrip ok")


if __name__ == "__main__":
    test_sequence()
    test_catchup()
    test_salawat()
    test_roundtrip()
    print("all ok")
