"""تشغيل الأذان والدعاء والتنبيه الافتراضي — محلياً بالكامل."""

from __future__ import annotations

import contextlib
import ctypes
import threading
import time
from pathlib import Path

from .constants import assets_dir, is_frozen, user_audio_dir

try:
    import miniaudio

    _MINIAUDIO_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    miniaudio = None
    _MINIAUDIO_ERROR = error

try:
    import winsound

    _WINSOUND_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    winsound = None
    _WINSOUND_ERROR = error

try:
    _MCI = ctypes.windll.winmm.mciSendStringW
    _MCI.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
    _MCI.restype = ctypes.c_uint
    _MCI_ERROR: Exception | None = None
except Exception as error:  # pragma: no cover
    _MCI = None
    _MCI_ERROR = error

SUPPORTED = (".mp3", ".wav", ".ogg", ".oga", ".flac", ".m4a", ".aac")

ADHAN_STEMS = ("adhan", "azan", "أذان", "اذان", "call_to_prayer")
FAJR_STEMS = ("adhan_fajr", "azan_fajr", "fajr", "أذان_الفجر", "اذان_الفجر")
DUA_STEMS = ("dua", "dua_adhan", "duaa", "doaa", "دعاء", "دعاء_الأذان")


# --------------------------------------------------------------------------- #
# الملفات
# --------------------------------------------------------------------------- #
def search_dirs() -> list[Path]:
    folders = [user_audio_dir(), assets_dir() / "adhan"]
    if not is_frozen():
        folders.append(Path(__file__).resolve().parent.parent / "assets" / "adhan")
    unique: list[Path] = []
    for folder in folders:
        if folder not in unique:
            unique.append(folder)
    return unique


def _find(names: tuple[str, ...]) -> Path | None:
    for folder in search_dirs():
        if not folder.is_dir():
            continue
        try:
            children = sorted(folder.iterdir())
        except OSError:
            continue
        for path in children:
            if path.is_file() and path.suffix.lower() in SUPPORTED:
                if path.stem.strip().lower() in names:
                    return path
    return None


def _find_configured(value: str) -> Path | None:
    if not value:
        return None
    path = Path(value).expanduser()
    if path.is_file() and path.suffix.lower() in SUPPORTED:
        return path
    return None


def adhan_path(config=None) -> Path | None:
    if config is not None:
        found = _find_configured(config.audio.adhan_file)
        if found:
            return found
    return _find(ADHAN_STEMS)


def fajr_path(config=None) -> Path | None:
    if config is not None:
        found = _find_configured(config.audio.fajr_file)
        if found:
            return found
    return _find(FAJR_STEMS) or adhan_path(config)


def dua_path(config=None) -> Path | None:
    if config is not None:
        found = _find_configured(config.audio.dua_file)
        if found:
            return found
    return _find(DUA_STEMS)


def alert_path() -> Path:
    bundled = assets_dir() / "sounds" / "alert.wav"
    if bundled.is_file():
        return bundled
    return Path(__file__).resolve().parent.parent / "assets" / "sounds" / "alert.wav"


def playlist(prayer_key: str, config=None) -> list[Path]:
    track = fajr_path(config) if prayer_key == "fajr" else adhan_path(config)
    result: list[Path] = []
    if track is not None:
        result.append(track)
    dua = dua_path(config)
    if dua is not None and dua not in result:
        result.append(dua)
    return result


def status_text() -> str:
    if miniaudio is not None:
        return "miniaudio (MP3 / WAV / OGG / FLAC)"
    if _MCI is not None:
        return "Windows MCI (MP3 / WAV)"
    if winsound is not None:
        return "winsound (WAV)"
    return "No audio backend"


def file_summary(config=None) -> list[tuple[str, str]]:
    def show(path: Path | None) -> str:
        return path.name if path else "—"

    return [
        ("adhan", show(adhan_path(config))),
        ("fajr", show(fajr_path(config))),
        ("dua", show(dua_path(config))),
    ]


# --------------------------------------------------------------------------- #
# التشغيل
# --------------------------------------------------------------------------- #
class AudioPlayer:
    def __init__(self, volume: int = 80) -> None:
        self._volume = max(0, min(100, int(volume)))
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._playing = False
        self._mci_alias: str | None = None
        self._mci_counter = 0
        self._device = None

    @property
    def volume(self) -> int:
        return self._volume

    def set_volume(self, value: int) -> None:
        self._volume = max(0, min(100, int(value)))

    def is_playing(self) -> bool:
        return self._playing

    def play(self, paths: list[Path], volume: int | None = None) -> bool:
        paths = [Path(path) for path in paths if Path(path).is_file()]
        if not paths:
            return False
        level = self._volume if volume is None else max(0, min(100, int(volume)))
        self.stop()
        self._stop.clear()
        worker = threading.Thread(
            target=self._run, args=(paths, level), name="salaty-audio", daemon=True
        )
        self._thread = worker
        worker.start()
        return True

    def play_prayer(self, prayer_key: str, config=None, volume: int | None = None) -> bool:
        paths = playlist(prayer_key, config)
        if not paths:
            self.play_alert(volume)
            return False
        return self.play(paths, volume)

    def playlist_duration(self, prayer_key: str, config=None) -> float | None:
        """المدة الكلية المتوقعة لتشغيل أذان الصلاة (بالثواني)، أو None إن لم توجد ملفات."""
        paths = playlist(prayer_key, config)
        if not paths:
            return None
        total = sum(self._duration(path) for path in paths)
        if len(paths) > 1:
            total += 0.8 * (len(paths) - 1)  # فاصل بين الملفات في _run
        return total

    def play_alert(self, volume: int | None = None) -> None:
        """تنبيه قصير، يُستخدم قبل الأذان وعند تفويت الصلاة."""
        path = alert_path()
        if path.is_file():
            threading.Thread(
                target=self._play_one_shot,
                args=(path, self._volume if volume is None else volume),
                daemon=True,
            ).start()
            return
        if winsound is not None:
            with contextlib.suppress(Exception):
                winsound.MessageBeep(winsound.MB_ICONASTERISK)

    def stop(self) -> None:
        self._stop.set()
        device = self._device
        if device is not None:
            with contextlib.suppress(Exception):
                device.stop()
        self._close_mci()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.5)
        self._thread = None
        self._playing = False

    # ------------------------------------------------------------------ #
    def _run(self, paths: list[Path], volume: int) -> None:
        self._playing = True
        try:
            for index, path in enumerate(paths):
                if self._stop.is_set():
                    break
                self._play_and_wait(path, volume, self._stop)
                if index < len(paths) - 1 and not self._stop.is_set():
                    self._sleep(0.8)
        finally:
            self._playing = False
            self._device = None
            self._close_mci()

    def _play_one_shot(self, path: Path, volume: int) -> None:
        self._play_and_wait(path, volume, threading.Event())

    def _sleep(self, seconds: float) -> None:
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end and not self._stop.is_set():
            time.sleep(0.05)

    def _play_and_wait(self, path: Path, volume: int, stop: threading.Event) -> bool:
        if stop.is_set():
            return False
        if miniaudio is not None:
            if self._play_miniaudio(path, volume, stop):
                return True
            if stop.is_set():
                return False
        if _MCI is not None:
            return self._play_mci(path, stop)
        if winsound is not None and path.suffix.lower() == ".wav":
            return self._play_winsound(path, stop)
        return False

    # --- miniaudio ---
    def _play_miniaudio(self, path: Path, volume: int, stop: threading.Event) -> bool:
        if miniaudio is None:
            return False
        factor = max(0, min(100, volume)) / 100.0
        if factor <= 0.01:
            return False

        def process(block):
            if factor >= 0.999:
                return block
            for index in range(len(block)):
                block[index] = int(block[index] * factor)
            return block

        try:
            source = miniaudio.stream_file(
                str(path),
                output_format=miniaudio.SampleFormat.SIGNED16,
                nchannels=2,
                sample_rate=44100,
                frames_to_read=4096,
            )
            finished = threading.Event()
            stream = miniaudio.stream_with_callbacks(
                source, frame_process_method=process, end_callback=finished.set
            )
            next(stream, None)
            device = miniaudio.PlaybackDevice(
                output_format=miniaudio.SampleFormat.SIGNED16,
                nchannels=2,
                sample_rate=44100,
                buffersize_msec=250,
            )
        except Exception:
            return False

        deadline = time.monotonic() + self._duration(path) + 10.0
        try:
            self._device = device
            with device:
                device.start(stream)
                while (
                    not finished.is_set()
                    and not stop.is_set()
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.05)
                device.stop()
        except Exception:
            return False
        finally:
            self._device = None
        return not stop.is_set()

    def _duration(self, path: Path) -> float:
        if miniaudio is not None:
            try:
                return float(miniaudio.get_file_info(str(path)).duration)
            except Exception:
                pass
        if path.suffix.lower() == ".wav":
            try:
                import wave

                with wave.open(str(path), "rb") as handle:
                    return handle.getnframes() / (handle.getframerate() or 1)
            except Exception:
                pass
        return 60.0

    # --- MCI ---
    def _mci(self, command: str) -> tuple[int, str]:
        if _MCI is None:
            return 1, ""
        buffer = ctypes.create_unicode_buffer(256)
        code = _MCI(ctypes.c_wchar_p(command), buffer, 256, None)
        return int(code), buffer.value

    def _play_mci(self, path: Path, stop: threading.Event) -> bool:
        self._mci_counter += 1
        alias = f"salaty{self._mci_counter}"
        media = "waveaudio" if path.suffix.lower() == ".wav" else "mpegvideo"
        code, _ = self._mci(f'open "{path}" type {media} alias {alias}')
        if code:
            code, _ = self._mci(f'open "{path}" alias {alias}')
        if code:
            return False
        self._mci_alias = alias
        self._mci(f"play {alias} from 0")
        while not stop.is_set():
            _, mode = self._mci(f"status {alias} mode")
            if mode != "playing":
                break
            time.sleep(0.08)
        self._mci(f"close {alias}")
        self._mci_alias = None
        return True

    def _close_mci(self) -> None:
        if self._mci_alias:
            self._mci(f"close {self._mci_alias}")
            self._mci_alias = None

    def _play_winsound(self, path: Path, stop: threading.Event) -> bool:
        if winsound is None:
            return False
        try:
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            return False
        end = time.monotonic() + self._duration(path)
        while time.monotonic() < end and not stop.is_set():
            time.sleep(0.05)
        with contextlib.suppress(Exception):
            winsound.PlaySound(None, winsound.SND_PURGE)
        return True
