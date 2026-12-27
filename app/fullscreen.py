"""كشف وجود برنامج يعمل بملء الشاشة."""

from __future__ import annotations

import ctypes
from ctypes import wintypes


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def foreground_is_fullscreen() -> bool:
    """يعيد True إذا كانت النافذة الأمامية تغطي الشاشة بالكامل."""
    try:
        user32 = ctypes.windll.user32
    except Exception:
        return False

    hwnd = user32.GetForegroundWindow()
    if not hwnd or not user32.IsWindowVisible(hwnd):
        return False

    rect = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False

    monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
    if not monitor:
        return False
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False

    screen = info.rcMonitor
    width = rect.right - rect.left
    height = rect.bottom - rect.top
    screen_width = screen.right - screen.left
    screen_height = screen.bottom - screen.top
    covers = (
        abs(rect.left - screen.left) <= 2
        and abs(rect.top - screen.top) <= 2
        and abs(width - screen_width) <= 2
        and abs(height - screen_height) <= 2
    )
    return bool(covers)


def desktop_size() -> tuple[int, int]:
    try:
        user32 = ctypes.windll.user32
        return int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))
    except Exception:
        return 1920, 1080


def work_area() -> tuple[int, int, int, int]:
    """مساحة الشاشة المتاحة فعلياً (بدون شريط المهام): x, y, width, height."""
    try:
        rect = RECT()
        if ctypes.windll.user32.SystemParametersInfoW(
            0x0030, 0, ctypes.byref(rect), 0
        ):
            width = int(rect.right - rect.left)
            height = int(rect.bottom - rect.top)
            if width > 0 and height > 0:
                return int(rect.left), int(rect.top), width, height
    except Exception:
        pass
    width, height = desktop_size()
    return 0, 0, width, height
