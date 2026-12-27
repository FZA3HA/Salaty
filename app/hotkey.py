"""اختصار لوحة مفاتيح عام (Ctrl+H) لإيقاف الأذان.

الفكرة: استخدام Low-Level Keyboard Hook مع تمرير المفتاح للبرامج الأخرى،
حتى لا يُسرق الاختصار من المتصفح أو أي تطبيق آخر.
"""

from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes

WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_QUIT = 0x0012
WM_USER = 0x0400
PM_NOREMOVE = 0x0000

MODIFIERS = {
    "ctrl": (0x11,),
    "control": (0x11,),
    "alt": (0x12,),
    "shift": (0x10,),
    "win": (0x5B, 0x5C),
    "windows": (0x5B, 0x5C),
    "cmd": (0x5B, 0x5C),
}

MODIFIER_ORDER = ("ctrl", "alt", "shift", "win")
MODIFIER_LABELS = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win"}

SPECIAL_KEYS = {
    "space": 0x20,
    "tab": 0x09,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "insert": 0x2D,
    "ins": 0x2D,
    "delete": 0x2E,
    "del": 0x2E,
    "home": 0x24,
    "end": 0x23,
    "pageup": 0x21,
    "pgup": 0x21,
    "pagedown": 0x22,
    "pgdn": 0x22,
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "pause": 0x13,
    "printscreen": 0x2C,
}
SPECIAL_KEYS.update({f"f{number}": 0x6F + number for number in range(1, 25)})

_SPECIAL_NAMES = {}
for _name, _code in SPECIAL_KEYS.items():
    if _name in ("return", "ins", "del", "pgup", "pgdn", "escape", "printscreen"):
        continue
    _SPECIAL_NAMES.setdefault(_code, _name.upper())


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


def parse(specification: str) -> tuple[frozenset[str], int] | None:
    """يحوّل ``Ctrl+H`` إلى (المعدّلات، رمز المفتاح). يعيد None إذا كان غير صالح."""
    if not specification:
        return None
    parts = [part.strip().lower() for part in str(specification).split("+")]
    if len(parts) < 2 or any(not part for part in parts):
        return None
    key = parts[-1]
    modifiers = frozenset(parts[:-1])
    if not modifiers or any(item not in MODIFIERS for item in modifiers):
        return None

    if key in SPECIAL_KEYS:
        code = SPECIAL_KEYS[key]
    elif len(key) == 1 and (key.isalpha() or key.isdigit()):
        code = ord(key.upper())
    else:
        return None
    return modifiers, code


def normalize(specification: str) -> str:
    """يعيد صيغة موحّدة مثل ``Ctrl+H``، أو نصاً فارغاً إذا كان غير صالح."""
    parsed = parse(specification)
    if parsed is None:
        return ""
    modifiers, code = parsed
    if code in _SPECIAL_NAMES:
        key = _SPECIAL_NAMES[code]
    else:
        key = chr(code)
    ordered = [MODIFIER_LABELS[name] for name in MODIFIER_ORDER if name in modifiers]
    return "+".join(ordered + [key])


def valid(specification: str) -> bool:
    return parse(specification) is not None


class GlobalHotkey:
    """اختصار عام لا يمنع وصول المفتاح إلى بقية البرامج."""

    def __init__(self, specification: str, callback) -> None:
        self.specification = specification
        self.callback = callback
        self._modifiers: frozenset[str] = frozenset()
        self._code = 0
        self._hook = None
        self._thread: threading.Thread | None = None
        self._thread_id = 0
        self._ready = threading.Event()
        self._procedure = None
        self._user32 = None
        self._last_trigger = 0.0

    # ------------------------------------------------------------------ #
    def start(self) -> bool:
        parsed = parse(self.specification)
        if parsed is None:
            return False
        self._modifiers, self._code = parsed
        self._ready.clear()
        self._thread = threading.Thread(
            target=self._run, name="salaty-hotkey", daemon=True
        )
        self._thread.start()
        self._ready.wait(2.0)
        return self._hook is not None

    def stop(self) -> None:
        thread_id = self._thread_id
        self._thread_id = 0
        if thread_id:
            try:
                ctypes.windll.user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)
            except Exception:
                pass
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.0)
        self._hook = None

    def _modifiers_down(self) -> bool:
        try:
            for name in self._modifiers:
                codes = MODIFIERS[name]
                if not any(self._user32.GetAsyncKeyState(code) & 0x8000 for code in codes):
                    return False
            return True
        except Exception:
            return False

    def _spaced_out(self) -> bool:
        now = time.monotonic()
        if now - self._last_trigger < 0.7:
            return True
        self._last_trigger = now
        return False

    def _run(self) -> None:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._user32 = user32

        prototype = ctypes.WINFUNCTYPE(
            ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
        )

        def handler(code, wparam, lparam):
            if code == 0 and wparam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                try:
                    info = ctypes.cast(
                        lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)
                    ).contents
                    if (
                        info.vkCode == self._code
                        and self._modifiers_down()
                        and not self._spaced_out()
                    ):
                        try:
                            self.callback()
                        except Exception:
                            pass
                except Exception:
                    pass
            return user32.CallNextHookEx(None, code, wparam, lparam)

        self._procedure = prototype(handler)
        user32.SetWindowsHookExW.argtypes = [
            ctypes.c_int,
            prototype,
            wintypes.HINSTANCE,
            wintypes.DWORD,
        ]
        user32.SetWindowsHookExW.restype = ctypes.c_void_p
        user32.CallNextHookEx.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        user32.CallNextHookEx.restype = ctypes.c_ssize_t
        user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        user32.UnhookWindowsHookEx.restype = wintypes.BOOL

        try:
            handle = user32.SetWindowsHookExW(
                WH_KEYBOARD_LL, self._procedure, None, 0
            )
        except Exception:
            handle = None
        self._hook = handle or None

        message = wintypes.MSG()
        try:
            user32.PeekMessageW(
                ctypes.byref(message), None, WM_USER, WM_USER, PM_NOREMOVE
            )
        except Exception:
            pass
        self._thread_id = int(kernel32.GetCurrentThreadId())
        self._ready.set()

        if self._hook is None:
            return

        try:
            while True:
                result = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
                if result <= 0:
                    break
                user32.TranslateMessageW(ctypes.byref(message))
                user32.DispatchMessageW(ctypes.byref(message))
        finally:
            try:
                user32.UnhookWindowsHookEx(self._hook)
            except Exception:
                pass
            self._hook = None
