"""Synthesised choir, mixed through the planned mics, so a layout can be heard."""

import math
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from . import engine as N

RATE = 44100
NOTES = (523.25, 392.0, 261.63, 130.81)  # one chord, soprano to bass


def voice(v, section, n):
    """A sung vowel: harmonics shaped by three formants, with slight vibrato."""
    f0 = NOTES[section] * 2 ** (((v * 37) % 17 - 8) / 1200)
    t = np.arange(n) / RATE
    rate = 5 + (v * 13 % 7) / 7
    phase = 2 * math.pi * f0 * (t - 0.006 * np.cos(2 * math.pi * rate * t + v) / (2 * math.pi * rate))
    out = np.zeros(n)
    for h in range(1, int(7000 / f0) + 1):
        f = h * f0
        form = 1 / (1 + ((f - 700) / 130) ** 2) + 0.6 / (1 + ((f - 1150) / 150) ** 2) + 0.35 / (1 + ((f - 2800) / 300) ** 2) + 0.03
        out += form / h ** 0.4 * np.sin(h * phase + h * h)
    return out


def render(mics, singers, room, across, rows, only=None, seconds=3.5):
    """The mix as 16-bit samples, always at the same loudness."""
    n = int(RATE * seconds)
    size = 2 ** math.ceil(math.log2(n + RATE // 4))
    f = np.fft.rfftfreq(size, 1 / RATE)
    f[0] = 1.0
    pick = [only] if only else [s for s in singers if s["i"] % across < 3 and s["row"] == min(1, rows - 1)]
    total = np.zeros(len(f), complex)
    for v, s in enumerate(pick):
        r, d, p, g, t = (None if q is None else q[:, 0, :].reshape(-1) for q in N.paths(s["p"], mics, room))
        k = 2 * math.pi * f / N.C
        h = np.zeros(len(f), complex)
        for i in range(len(r)):
            part = np.exp(-1j * k * d[i]) * (p[i] + g[i])
            h += part if t is None else part * N.tube(t[i], f)
        total += np.fft.rfft(voice(v, s["s"], n), size) * h
    out = np.fft.irfft(total, size)[:n]
    out *= 0.12 / (math.sqrt(float((out ** 2).mean())) or 1)
    t = np.arange(n) / RATE
    out *= np.minimum(1, np.minimum(t / 0.15, (n - np.arange(n)) / RATE / 0.4))
    peak = float(np.abs(out).max())
    return (out * (0.9 / peak if peak > 0.9 else 1) * 32767).astype("<i2")


class Player:
    """Plays through what each system already has, so no codec library is needed."""

    def __init__(self):
        self.path = Path(tempfile.mkdtemp(prefix="cleansum-")) / "mix.wav"
        self.job = None

    def play(self, samples):
        """Returns False if this computer has no player we know."""
        self.stop()
        with wave.open(str(self.path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(samples.tobytes())
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(str(self.path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            return True
        tool = next((t for t in ("afplay", "pw-play", "paplay", "aplay") if shutil.which(t)), None)
        if tool:
            self.job = subprocess.Popen([tool, str(self.path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return bool(tool)

    def stop(self):
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(None, 0)
        elif self.job and self.job.poll() is None:
            self.job.terminate()

    def close(self):
        self.stop()
        shutil.rmtree(self.path.parent, ignore_errors=True)
