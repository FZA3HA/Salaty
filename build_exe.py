"""بناء Salaty عبر PyInstaller لكل أنظمة الديسكتوب (Windows / Linux / macOS).

الاستخدام:
    python build_exe.py             # ملف واحد
    python build_exe.py --onedir    # مجلد

على ويندوز الناتج ``dist/Salaty.exe``، وعلى لينكس/ماك ``dist/Salaty``.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "Salaty"
ICON = ROOT / "assets" / "img" / "salaty.ico"
IS_WINDOWS = sys.platform.startswith("win")
EXE_SUFFIX = ".exe" if IS_WINDOWS else ""

HIDDEN = [
    "app.ui.main_window",
    "app.ui.settings_window",
    "app.ui.popup",
    "app.ui.adhan_screen",
    "app.ui.theme",
    "app.tray",
    "app.audio",
    "app.reminders",
    "app.prayer_times",
    "app.geolocation",
    "app.fullscreen",
    "app.notifier",
    "app.autostart",
    "app.single_instance",
    "app.hijri",
    "app.hotkey",
    "app.glass",
    "PIL._tkinter_finder",
    "miniaudio",
    "cffi",
]
if IS_WINDOWS:
    HIDDEN += ["pystray._win32", "winotify"]

COLLECT = ["adhanpy", "hijridate", "tzdata", "miniaudio", "plyer", "pystray", "imageio_ffmpeg"]
if IS_WINDOWS:
    COLLECT.append("winotify")


def clean() -> None:
    for folder in ("build", "dist"):
        target = ROOT / folder
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
            print(f"removed {folder}/")


def build(onefile: bool = True) -> int:
    if IS_WINDOWS and not ICON.is_file():
        print(f"missing icon: {ICON}")
        return 1

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--name",
        NAME,
    ]
    if IS_WINDOWS:
        command += ["--windowed", "--icon", str(ICON)]
    elif sys.platform == "darwin":
        command += ["--windowed"]
    command += [
        "--onefile" if onefile else "--onedir",
        "--add-data",
        f"assets{os.pathsep}assets",
    ]
    for module in COLLECT:
        command += ["--collect-all", module]
    for module in HIDDEN:
        command += ["--hidden-import", module]
    command.append(str(ROOT / "main.py"))

    print("running:", " ".join(command))
    result = subprocess.run(command, cwd=str(ROOT))
    if result.returncode != 0:
        print("\nbuild failed")
        return result.returncode

    exe_name = f"{NAME}{EXE_SUFFIX}"
    target = ROOT / "dist" / (exe_name if onefile else f"{NAME}/{exe_name}")
    if not target.exists():
        print("\nexe not found")
        return 1
    size = target.stat().st_size / (1024 * 1024)
    print("\n" + "=" * 60)
    print(f"built: {target}")
    print(f"size:  {size:.1f} MB")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    clean()
    sys.exit(build("--onedir" not in sys.argv))
