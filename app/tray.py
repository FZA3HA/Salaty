"""أيقونة شريط المهام (System Tray)."""

from __future__ import annotations

import contextlib
import threading

from . import i18n
from .constants import assets_dir

try:
    import pystray
    from PIL import Image

    _TRAY_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    pystray = None
    Image = None
    _TRAY_ERROR = error


def available() -> bool:
    return pystray is not None and Image is not None


def _icon_image():
    if Image is None:
        return None
    candidates = [assets_dir() / "img" / "salaty.ico", assets_dir() / "img" / "emblem.png"]
    for path in candidates:
        if path.is_file():
            try:
                image = Image.open(path)
                image.load()
                return image.convert("RGBA")
            except Exception:
                continue
    image = Image.new("RGBA", (64, 64), (20, 30, 48, 255))
    return image


class TrayIcon:
    def __init__(
        self,
        on_open,
        on_settings,
        on_stop_adhan,
        on_toggle,
        on_quit,
    ) -> None:
        self.on_open = on_open
        self.on_settings = on_settings
        self.on_stop_adhan = on_stop_adhan
        self.on_toggle = on_toggle
        self.on_quit = on_quit
        self._icon = None
        self._thread: threading.Thread | None = None
        self._paused = False
        self._tooltip = i18n.t("app_name")

    def start(self) -> bool:
        if not available() or self._icon is not None:
            return False
        image = _icon_image()
        if image is None:
            return False
        menu = pystray.Menu(
            pystray.MenuItem(
                i18n.t("tray_open"), lambda *_: self._call(self.on_open), default=True
            ),
            pystray.MenuItem(i18n.t("tray_settings"), lambda *_: self._call(self.on_settings)),
            pystray.MenuItem(
                i18n.t("tray_stop_adhan"),
                lambda *_: self._call(self.on_stop_adhan),
            ),
            pystray.MenuItem(
                lambda _item: i18n.t("tray_resume") if self._paused else i18n.t("tray_pause"),
                lambda *_: self._call(self.on_toggle),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(i18n.t("tray_quit"), lambda *_: self._call(self.on_quit)),
        )
        self._icon = pystray.Icon("salaty", image, self._tooltip, menu)
        self._thread = threading.Thread(target=self._run, name="salaty-tray", daemon=True)
        self._thread.start()
        return True

    def _run(self) -> None:
        try:
            self._icon.run()
        except Exception:
            self._icon = None

    @staticmethod
    def _call(callback) -> None:
        with contextlib.suppress(Exception):
            callback()

    def set_tooltip(self, text: str) -> None:
        self._tooltip = text
        if self._icon is not None:
            with contextlib.suppress(Exception):
                self._icon.title = text

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        if self._icon is not None:
            with contextlib.suppress(Exception):
                self._icon.update_menu()

    def notify(self, title: str, message: str) -> None:
        if self._icon is None:
            return
        with contextlib.suppress(Exception):
            self._icon.notify(message, title)

    def stop(self) -> None:
        icon = self._icon
        self._icon = None
        if icon is not None:
            with contextlib.suppress(Exception):
                icon.stop()
