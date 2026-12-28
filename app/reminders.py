"""محرك التذكيرات: قبل الأذان، الأذان، الإقامة، الفائتة، والصلاة على النبي."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from . import i18n
from .config import AppConfig, parse_iso
from .prayer_times import PrayerEngine, PrayerSlot, format_clock

GRACE_SECONDS = 75
IQAMA_GRACE_SECONDS = 150
MISSED_GRACE_SECONDS = 3600
SALAWAT_KEY = "salawat"


@dataclass
class ReminderEvent:
    kind: str
    prayer_key: str = ""
    key: str = ""
    title: str = ""
    body: str = ""
    clock: str = ""
    actions: bool = False
    sound: str = ""          # "" | "alert" | "adhan"
    salawat_index: int = 0
    at: datetime | None = None


class ReminderEngine:
    def __init__(self, config: AppConfig, engine: PrayerEngine) -> None:
        self.config = config
        self.engine = engine
        self._dirty = False

    # ------------------------------------------------------------------ #
    @property
    def hour_format(self) -> str:
        return "12"

    @staticmethod
    def key_for(slot: PrayerSlot) -> str:
        return f"{slot.time.date().isoformat()}:{slot.key}"

    def _seen(self, bucket: str, key: str) -> bool:
        return self.config.state.has(bucket, key)

    def _mark(self, bucket: str, key: str) -> None:
        self.config.state.mark(bucket, key)
        self._dirty = True

    def mark_prayed(self, key: str) -> None:
        state = self.config.state
        state.clear_prayer(key)
        state.mark("prayed", key)
        self._dirty = True

    def snooze(self, key: str) -> None:
        until = self.engine.now() + timedelta(
            minutes=self.config.reminders.snooze_minutes
        )
        self.config.state.snooze[key] = until.isoformat(timespec="seconds")
        self._dirty = True

    @property
    def has_changes(self) -> bool:
        return self._dirty

    def clear_changes(self) -> None:
        self._dirty = False

    # ------------------------------------------------------------------ #
    def poll(self, now: datetime | None = None) -> list[ReminderEvent]:
        moment = now or self.engine.now()
        events: list[ReminderEvent] = []
        if not self.config.reminders.enabled:
            return events

        keep = {
            moment.date().isoformat(),
            (moment.date() - timedelta(days=1)).isoformat(),
        }
        self.config.state.prune(keep)

        for day in self.engine.relevant_days(moment):
            for slot in day.obligatory:
                events.extend(self._poll_prayer(slot, moment))

        events.extend(self._poll_salawat(moment))

        catchups = [event for event in events if event.kind == "catchup"]
        if len(catchups) > 1:
            latest = max(catchups, key=lambda event: event.at or moment)
            events = [event for event in events if event.kind != "catchup"]
            events.append(latest)
        return events

    # ------------------------------------------------------------------ #
    def _poll_prayer(self, slot: PrayerSlot, now: datetime) -> list[ReminderEvent]:
        key = self.key_for(slot)
        state = self.config.state
        settings = self.config.reminders
        events: list[ReminderEvent] = []
        clock = format_clock(slot.time, self.hour_format)

        if self._seen("prayed", key):
            return events

        if not settings.notify_for(slot.key):
            # الصلاة معطّلة من «إعدادات كل صلاة»: علّمها مقروءة حتى لا تنفجر تنبيهات عند إعادة التفعيل.
            for bucket in ("pre", "adhan", "iqama", "missed1", "missed2"):
                self._mark(bucket, key)
            return events

        # 1) تذكير قبل الأذان (دقائق خاصة بهذه الصلاة)
        pre = settings.pre_for(slot.key, slot.time)
        if pre > 0 and not self._seen("pre", key):
            start = slot.time - timedelta(minutes=pre)
            if start <= now < slot.time:
                self._mark("pre", key)
                events.append(
                    ReminderEvent(
                        kind="pre",
                        prayer_key=slot.key,
                        key=key,
                        title=i18n.t("pre_title", prayer=i18n.prayer_name_for(slot.key, slot.time)),
                        body=i18n.t(
                            "pre_body",
                            duration=i18n.minutes_text(pre),
                            prayer=i18n.prayer_name_for(slot.key, slot.time),
                            time=clock,
                        ),
                        clock=clock,
                        sound="alert",
                    )
                )

        # 2) دخول وقت الأذان
        if not self._seen("adhan", key) and now >= slot.time:
            late = (now - slot.time).total_seconds()
            if late <= GRACE_SECONDS:
                self._mark("adhan", key)
                events.append(
                    ReminderEvent(
                        kind="adhan",
                        prayer_key=slot.key,
                        key=key,
                        title=i18n.t(
                            "adhan_title", prayer=i18n.prayer_name_for(slot.key, slot.time)
                        ),
                        body=i18n.t(
                            "adhan_body",
                            time=clock,
                            iqama=i18n.minutes_text(settings.iqama_for(slot.key)),
                        ),
                        clock=clock,
                        actions=False,
                        sound="adhan",
                    )
                )
            elif late <= settings.catchup_minutes * 60:
                self._mark("adhan", key)
                self._mark("iqama", key)
                self._mark("missed1", key)
                if late >= settings.missed_second_minutes * 60:
                    self._mark("missed2", key)
                events.append(
                    ReminderEvent(
                        kind="catchup",
                        prayer_key=slot.key,
                        key=key,
                        title=i18n.t(
                            "catchup_title", prayer=i18n.prayer_name_for(slot.key, slot.time)
                        ),
                        body=i18n.t("catchup_body", time=clock),
                        clock=clock,
                        actions=True,
                        sound="alert",
                        at=slot.time,
                    )
                )
                return events
            else:
                self._mark("adhan", key)

        if self._seen("prayed", key):
            return events

        # 3) تذكير من نسي (قبل الإقامة إن تزامنا)
        first_due = slot.time + timedelta(minutes=settings.missed_first_minutes)
        second_due = slot.time + timedelta(minutes=settings.missed_second_minutes)
        if now >= second_due and not self._seen("missed2", key):
            if (now - second_due).total_seconds() <= MISSED_GRACE_SECONDS:
                events.append(
                    self._missed_event(slot, key, clock, now, final=True)
                )
            self._mark("missed1", key)
            self._mark("missed2", key)
        elif now >= first_due and not self._seen("missed1", key):
            if (now - first_due).total_seconds() <= MISSED_GRACE_SECONDS:
                events.append(
                    self._missed_event(slot, key, clock, now, final=False)
                )
            self._mark("missed1", key)

        # 4) الإقامة
        iqama = settings.iqama_for(slot.key)
        if iqama > 0 and not self._seen("iqama", key):
            due = slot.time + timedelta(minutes=iqama)
            if now >= due:
                if (now - due).total_seconds() <= IQAMA_GRACE_SECONDS:
                    events.append(
                        ReminderEvent(
                            kind="iqama",
                            prayer_key=slot.key,
                            key=key,
                            title=i18n.t(
                                "iqama_title", prayer=i18n.prayer_name_for(slot.key, slot.time)
                            ),
                            body=i18n.t(
                                "iqama_body", prayer=i18n.prayer_name_for(slot.key, slot.time)
                            ),
                            clock=clock,
                        )
                    )
                self._mark("iqama", key)

        # 5) «ذكّرني بعد»
        snoozed = parse_iso(state.snooze.get(key, ""))
        if snoozed is not None and now >= snoozed:
            state.snooze.pop(key, None)
            self._dirty = True
            events.append(
                self._missed_event(slot, key, clock, now, final=False)
            )

        return events

    def _missed_event(
        self, slot: PrayerSlot, key: str, clock: str, now: datetime, final: bool
    ) -> ReminderEvent:
        name = i18n.prayer_name_for(slot.key, slot.time)
        elapsed = max(1, int((now - slot.time).total_seconds() // 60))
        title_key = "missed2_title" if final else "missed_title"
        body_key = "missed2_body" if final else "missed_body"
        return ReminderEvent(
            kind="missed2" if final else "missed",
            prayer_key=slot.key,
            key=key,
            title=i18n.t(title_key, prayer=name),
            body=i18n.t(body_key, duration=i18n.minutes_text(elapsed), prayer=name),
            clock=clock,
            actions=True,
            sound="alert",
        )

    # ------------------------------------------------------------------ #
    def _poll_salawat(self, now: datetime) -> list[ReminderEvent]:
        settings = self.config.reminders
        if not settings.salawat_enabled:
            return []
        state = self.config.state
        last = parse_iso(state.salawat_last)
        interval = timedelta(minutes=settings.salawat_interval_minutes)
        if last is None:
            state.salawat_last = now.isoformat(timespec="seconds")
            self._dirty = True
            return []
        if last > now + timedelta(minutes=1):
            # طابع زمني مستقبلي (بعد تغيير ساعة النظام) كان يوقف التذكير شهوراً.
            state.salawat_last = now.isoformat(timespec="seconds")
            self._dirty = True
            return []
        if now - last < interval:
            return []
        index = int(state.salawat_index or 0)
        state.salawat_index = index + 1
        state.salawat_last = now.isoformat(timespec="seconds")
        self._dirty = True
        return [
            ReminderEvent(
                kind="salawat",
                title=i18n.t("salawat_title"),
                body=i18n.salawat_text(index),
                salawat_index=index,
            )
        ]
