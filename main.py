"""صلاتي — مواقيت الصلاة والتذكيرات، يعمل في شريط المهام."""

from __future__ import annotations

import ctypes
import sys
import traceback
from datetime import datetime
from pathlib import Path


def _dpi() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _log_error(text: str) -> Path | None:
    try:
        from app.constants import app_data_dir

        folder = app_data_dir()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "error.log"
        with path.open("a", encoding="utf-8") as file:
            file.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}]\n{text}\n")
        return path
    except Exception:
        return None


def _fatal(message: str) -> None:
    _log_error(message)
    try:
        import tkinter.messagebox as messagebox

        messagebox.showerror("Salaty", message)
    except Exception:
        try:
            ctypes.windll.user32.MessageBoxW(0, message, "Salaty", 0x10)
        except Exception:
            pass


def _check_dependencies() -> None:
    missing = []
    for module, package in (
        ("customtkinter", "customtkinter"),
        ("adhanpy", "adhanpy"),
        ("PIL", "pillow"),
        ("miniaudio", "miniaudio"),
        ("pystray", "pystray"),
        ("tzdata", "tzdata"),
    ):
        try:
            __import__(module)
        except Exception:
            missing.append(package)
    if missing:
        _fatal(
            "Missing packages:\n  "
            + "\n  ".join(missing)
            + "\n\nRun setup.bat or: pip install -r requirements.txt"
        )
        raise SystemExit(1)


def main() -> int:
    _dpi()
    _check_dependencies()

    from app import autostart, i18n
    from app import config as config_module

    config_file = config_module.config_path()
    first_run = not config_file.exists()
    config = config_module.load(config_file)
    i18n.set_language(config.ui.language)

    from app.single_instance import acquire, activate, release
    from app.ui.main_window import MainWindow

    if not acquire():
        title = f"{i18n.t('app_name')} — {i18n.t('tagline')}"
        if not activate(title):
            try:
                import tkinter.messagebox as messagebox

                messagebox.showinfo(i18n.t("app_name"), i18n.t("already_running"))
            except Exception:
                pass
        return 0

    window = None
    try:
        autostart.apply(config.ui.autostart)
        window = MainWindow(config, config_file, first_run=first_run)
        if ("--minimized" in sys.argv or config.ui.start_minimized) and window.tray:
            window.after(700, window.hide_window)
        window.mainloop()
        return 0
    finally:
        if window is not None:
            try:
                window.quit_app()
            except Exception:
                pass
        release()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        details = traceback.format_exc()
        path = _log_error(details)
        _fatal(
            "Unexpected error:\n"
            + details.strip().splitlines()[-1]
            + (f"\n\nLog: {path}" if path else "")
        )
        sys.exit(1)
