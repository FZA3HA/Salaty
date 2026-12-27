"""إنشاء ملف التنبيه الافتراضي assets/sounds/alert.wav."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

RATE = 44100


def tone(frequency: float, seconds: float, volume: float = 0.5) -> list[int]:
    total = int(RATE * seconds)
    fade = int(RATE * 0.04)
    samples: list[int] = []
    for index in range(total):
        envelope = 1.0
        if index < fade:
            envelope = index / fade
        elif index > total - fade:
            envelope = (total - index) / fade
        value = math.sin(2 * math.pi * frequency * index / RATE)
        samples.append(int(32767 * volume * envelope * value))
    return samples


def generate(path: Path) -> None:
    samples = tone(880.0, 0.28) + [0] * int(RATE * 0.06)
    samples += tone(660.0, 0.34) + [0] * int(RATE * 0.06)
    samples += tone(880.0, 0.30)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(struct.pack("<h", value) for value in samples))


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "assets" / "sounds" / "alert.wav"
    generate(target)
    print(f"wrote {target}")
