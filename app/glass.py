"""تأثير الزجاج (Acrylic / Blur) لنوافذ ويندوز."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

WCA_ACCENT_POLICY = 19
ACCENT_ENABLE_BLURBEHIND = 3
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWCP_ROUND = 2


class ACCENTPOLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),
        ("AnimationId", ctypes.c_int),
    ]


class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("SizeOfData", ctypes.c_size_t),
    ]


def _window_handle(window) -> int:
    try:
        hwnd = int(window.winfo_id())
    except Exception:
        return 0
    try:
        parent = int(ctypes.windll.user32.GetParent(hwnd))
        if parent:
            return parent
    except Exception:
        pass
    return hwnd


def _set_accent(hwnd: int, state: int, tint: int, flags: int = 2) -> bool:
    try:
        user32 = ctypes.windll.user32
        accent = ACCENTPOLICY()
        accent.AccentState = state
        accent.AccentFlags = flags
        accent.GradientColor = tint
        data = WINDOWCOMPOSITIONATTRIBDATA()
        data.Attribute = WCA_ACCENT_POLICY
        data.SizeOfData = ctypes.sizeof(accent)
        data.Data = ctypes.cast(ctypes.byref(accent), ctypes.c_void_p)
        function = user32.SetWindowCompositionAttribute
        function.argtypes = [
            wintypes.HWND,
            ctypes.POINTER(WINDOWCOMPOSITIONATTRIBDATA),
        ]
        function.restype = wintypes.BOOL
        return bool(function(hwnd, ctypes.byref(data)))
    except Exception:
        return False


def apply(window, tint: int = 0xB4000000) -> bool:
    """يجعل النافذة شفافة/زجاجية. ``tint`` بصيغة AABBGGRR."""
    hwnd = _window_handle(window)
    if not hwnd:
        return False

    ok = _set_accent(hwnd, ACCENT_ENABLE_ACRYLICBLURBEHIND, tint)
    if not ok:
        ok = _set_accent(hwnd, ACCENT_ENABLE_BLURBEHIND, tint)

    try:
        dwm = ctypes.windll.dwmapi
        dark = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(
            hwnd,
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(dark),
            ctypes.sizeof(dark),
        )
        round_corners = ctypes.c_int(DWMWCP_ROUND)
        dwm.DwmSetWindowAttribute(
            hwnd,
            DWMWA_WINDOW_CORNER_PREFERENCE,
            ctypes.byref(round_corners),
            ctypes.sizeof(round_corners),
        )
    except Exception:
        pass
    return ok
