"""منع تشغيل أكثر من نسخة، وإظهار النسخة القائمة."""

from __future__ import annotations

import ctypes

ERROR_ALREADY_EXISTS = 183
MUTEX_NAME = "Salaty.PrayerTimes.SingleInstance"
_handle = None


def acquire() -> bool:
    global _handle
    try:
        kernel32 = ctypes.windll.kernel32
        _handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
        return kernel32.GetLastError() != ERROR_ALREADY_EXISTS
    except Exception:
        return True


def release() -> None:
    global _handle
    if _handle:
        try:
            ctypes.windll.kernel32.CloseHandle(_handle)
        except Exception:
            pass
        _handle = None


def activate(title: str) -> bool:
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, title)
        if not hwnd:
            return False
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False
