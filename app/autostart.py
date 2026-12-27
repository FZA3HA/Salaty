"""التشغيل التلقائي: سجل ويندوز، وملف .desktop على لينكس، وLaunchAgent على ماك."""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import winreg

    _REG_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    winreg = None
    _REG_ERROR = error

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "Salaty"
LINUX_APP_ID = "salaty"
MAC_LABEL = "com.fza3ha.salaty"


def platform() -> str:
    name = sys.platform
    if name.startswith("win"):
        return "windows"
    if name == "darwin":
        return "macos"
    return "linux"


def _raw_command() -> str:
    """الأمر كما يُكتب في ملف التشغيل التلقائي (لينكس/ماك — بلا اقتباس ويندوز)."""
    if getattr(sys, "frozen", False):
        return f"{sys.executable} --minimized"
    script = Path(__file__).resolve().parent.parent / "main.py"
    return f"{sys.executable} {script} --minimized"


def command() -> str:
    """الأمر المسجل في نظام التشغيل الحالي (على ويندوز: مقتبس كما كان دائماً)."""
    if platform() != "windows":
        return _raw_command()
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    executable = Path(sys.executable)
    pythonw = executable.with_name("pythonw.exe")
    if pythonw.is_file():
        executable = pythonw
    script = Path(__file__).resolve().parent.parent / "main.py"
    return f'"{executable}" "{script}" --minimized'
    return raw


# --------------------------------------------------------------------------- #
# مسارات ملفات التشغيل التلقائي (لينكس / ماك)
# --------------------------------------------------------------------------- #
def _linux_file() -> Path:
    return Path.home() / ".config" / "autostart" / f"{LINUX_APP_ID}.desktop"


def _mac_file() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{MAC_LABEL}.plist"


def _linux_content() -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Salaty\n"
        "Comment=Prayer times tray app\n"
        f"Exec={_raw_command()}\n"
        "X-GNOME-Autostart-enabled=true\n"
        "Hidden=false\n"
    )


def _mac_content() -> str:
    program = _raw_command().split(" --minimized", 1)[0]
    args = program.split(" ")
    items = "\n".join(f"        <string>{arg}</string>" for arg in args if arg)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n<dict>\n'
        "    <key>Label</key>\n"
        f"    <string>{MAC_LABEL}</string>\n"
        "    <key>ProgramArguments</key>\n"
        "    <array>\n"
        f"{items}\n"
        "    </array>\n"
        "    <key>RunAtLoad</key>\n"
        "    <true/>\n"
        "</dict>\n</plist>\n"
    )


def _file_current() -> str:
    target = _mac_file() if platform() == "macos" else _linux_file()
    try:
        if not target.is_file():
            return ""
        text = target.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    if platform() == "linux":
        for line in text.splitlines():
            if line.startswith("Exec="):
                return line[5:].strip()
        return text.strip()[:1]  # موجود لكن بلا Exec — غير مطابق
    return _raw_command() if MAC_LABEL in text else ""


def _file_set(enabled: bool) -> bool:
    target = _mac_file() if platform() == "macos" else _linux_file()
    try:
        if enabled:
            target.parent.mkdir(parents=True, exist_ok=True)
            content = _mac_content() if platform() == "macos" else _linux_content()
            target.write_text(content, encoding="utf-8")
        elif target.is_file():
            target.unlink()
        return True
    except OSError:
        return False


# --------------------------------------------------------------------------- #
# واجهة موحدة لكل المنصات
# --------------------------------------------------------------------------- #
def current() -> str:
    """الأمر المسجّل حالياً، أو نص فارغ إن لم يوجد."""
    if platform() == "windows":
        if winreg is None:
            return ""
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                value, _ = winreg.QueryValueEx(key, VALUE_NAME)
            return str(value or "")
        except OSError:
            return ""
    return _file_current()


def is_enabled() -> bool:
    return bool(current())


def matches() -> bool:
    """هل إعداد التشغيل التلقائي يشير إلى نسخة البرنامج الحالية؟"""
    saved = current().strip()
    if not saved:
        return False
    return saved.lower() == command().lower()


def enable() -> bool:
    if platform() == "windows":
        if winreg is None:
            return False
        try:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
                winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command())
            return True
        except OSError:
            return False
    return _file_set(True)


def disable() -> bool:
    if platform() == "windows":
        if winreg is None:
            return False
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, VALUE_NAME)
            return True
        except OSError:
            return True
    return _file_set(False)


def apply(enabled: bool) -> bool:
    """يضبط التشغيل التلقائي ويصلح المسار إن انتقل ملف التشغيل."""
    if enabled:
        if matches():
            return True
        return enable()
    if not is_enabled():
        return True
    return disable()
