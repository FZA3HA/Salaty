"""تشغيل الواجهة والتقاط صور للتحقق البصري."""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import ImageGrab

from app import config as config_module
from app import i18n
from app.ui.main_window import MainWindow

OUT = ROOT / "tools" / "shots"
OUT.mkdir(exist_ok=True)


def grab(window, name: str) -> None:
    window.update()
    time.sleep(0.4)
    window.update()
    x = window.winfo_rootx()
    y = window.winfo_rooty()
    w = window.winfo_width()
    h = window.winfo_height()
    image = ImageGrab.grab(bbox=(x, y, x + w, y + h))
    image.save(OUT / name)
    print(OUT / name)


def main() -> None:
    cfg = config_module.AppConfig()
    cfg.sanitize()
    i18n.set_language(cfg.ui.language)
    path = ROOT / "tools" / "_ui_config.json"
    window = MainWindow(cfg, path, first_run=False)
    window.update()
    grab(window, "main_ar.png")
    window.open_settings()
    window.update()
    time.sleep(0.6)
    settings = window.settings_window
    if settings is not None:
        grab(settings, "settings_ar.png")
        settings.destroy()
    window.quit_app()
    if path.exists():
        path.unlink()


if __name__ == "__main__":
    main()
