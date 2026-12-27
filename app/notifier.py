"""إشعارات ويندوز النصية (بدون صوت) للتذكيرات الخفيفة."""

from __future__ import annotations

import sys

try:
    import winotify

    _WINOTIFY_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    winotify = None
    _WINOTIFY_ERROR = error

try:
    from plyer import notification as plyer_notification

    _PLYER_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    plyer_notification = None
    _PLYER_ERROR = error

APP_ID = "Microsoft.Windows.PowerShell"
DISPLAY_NAME = "Salaty"


def available() -> bool:
    return bool(winotify or plyer_notification)


def notify(title: str, message: str, silent: bool = True) -> bool:
    if winotify is not None and sys.platform.startswith("win"):
        try:
            toast = winotify.Notification(
                app_id=APP_ID, title=title, msg=message, duration="short"
            )
            if silent:
                audio = getattr(winotify.audio, "Silent", None)
                if audio is not None:
                    toast.set_audio(audio, loop=False)
            toast.show()
            return True
        except Exception:
            pass
    if plyer_notification is not None:
        try:
            plyer_notification.notify(
                title=title, message=message, app_name=DISPLAY_NAME, timeout=8
            )
            return True
        except Exception:
            pass
    return False
