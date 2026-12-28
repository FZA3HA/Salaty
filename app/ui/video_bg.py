"""خلفية فيديو شاشة الأذان: فريمات من ffmpeg تُرسم على Canvas (الصوت يشغّله مشغل الصوت)."""

from __future__ import annotations

import queue
import shutil
import subprocess
import threading
from pathlib import Path

from PIL import Image

from ..constants import assets_dir


def ffmpeg_exe() -> str | None:
    try:
        from imageio_ffmpeg import get_ffmpeg_exe

        path = get_ffmpeg_exe()
        if path and Path(path).is_file():
            return path
    except Exception:
        pass
    return shutil.which("ffmpeg")


def video_path_for(prayer_key: str) -> Path | None:
    """فيديو الفجر إن وُجد، وإلا فيديو الأذان العام لكل الصلوات."""
    base = assets_dir() / "video"
    if prayer_key == "fajr":
        fajr = base / "fajr.mp4"
        if fajr.is_file():
            return fajr
    adhan = base / "adhan.mp4"
    return adhan if adhan.is_file() else None


def video_playlist_for(prayer_key: str) -> list[Path]:
    """تسلسل العرض أثناء الأذان: فيديو الأذان (أو الفجر) ثم فيديو الدعاء إن وُجد."""
    result: list[Path] = []
    first = video_path_for(prayer_key)
    if first is not None:
        result.append(first)
    dua = assets_dir() / "video" / "dua.mp4"
    if dua.is_file() and dua not in result:
        result.append(dua)
    return result


class FrameProducer(threading.Thread):
    """يقرأ فريمات الفيديو بعرض/ارتفاع الشاشة ويضعها في طابور صغير.

    ملف واحد يُعاد في حلقة (loop) ليغطي مدة الدعاء الصوتي؛ وملفات متعددة
    تُشغَّل بالتسلسل مرة واحدة كلٌّ منها (أذان ثم دعاء).
    """

    def __init__(self, paths, width: int, height: int) -> None:
        super().__init__(daemon=True, name="salaty-video")
        if isinstance(paths, (str, Path)):
            paths = [paths]
        self._paths = [str(p) for p in paths]
        self.width = max(16, int(width))
        self.height = max(16, int(height))
        self.frames: queue.Queue[Image.Image] = queue.Queue(maxsize=3)
        self.stop_event = threading.Event()
        self._proc: subprocess.Popen | None = None

    def stop(self) -> None:
        self.stop_event.set()
        proc = self._proc
        if proc is not None:
            try:
                proc.terminate()
            except Exception:
                pass

    def _play_segment(self, exe: str, path: str, loop: bool) -> None:
        vf = (
            f"scale={self.width}:{self.height}:force_original_aspect_ratio=increase,"
            f"crop={self.width}:{self.height},fps=24"
        )
        cmd = [exe, "-v", "error"]
        if loop:
            cmd += ["-stream_loop", "-1"]
        cmd += [
            "-i", path,
            "-vf", vf,
            "-an",
            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "pipe:1",
        ]
        try:
            self._proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
            )
        except Exception:
            return
        size = self.width * self.height * 3
        stream = self._proc.stdout
        if stream is None:
            return
        while not self.stop_event.is_set():
            data = bytearray()
            while len(data) < size and not self.stop_event.is_set():
                chunk = stream.read(size - len(data))
                if not chunk:
                    break
                data += chunk
            if len(data) < size:
                break
            image = Image.frombytes("RGB", (self.width, self.height), bytes(data))
            while not self.stop_event.is_set():
                try:
                    self.frames.put(image, timeout=0.5)
                    break
                except queue.Full:
                    try:
                        self.frames.get_nowait()
                    except queue.Empty:
                        pass
        try:
            self._proc.terminate()
        except Exception:
            pass

    def run(self) -> None:
        exe = ffmpeg_exe()
        if not exe:
            return
        loop_single = len(self._paths) == 1
        for path in self._paths:
            if self.stop_event.is_set():
                break
            self._play_segment(exe, path, loop_single)
