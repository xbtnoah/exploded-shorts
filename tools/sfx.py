"""Sound effects made in code (no downloads, no licences): whoosh for cuts,
pop for labels, tick for numbers, ding for stat cards, low room tone.

  python tools/sfx.py            -> assets/sfx/*.wav

compose.py places them automatically; set "sfx": false in short.json to skip.
"""
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "sfx")
SR = 48000


def _save(name, x):
    x = np.clip(x / (np.abs(x).max() + 1e-9) * 0.8, -1, 1)
    st = np.stack([x, x], 1)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def _lowpass(x, cut):
    """One-pole low-pass with a cutoff that can change per sample."""
    cut = np.broadcast_to(cut, x.shape)
    a = 1 - np.exp(-2 * np.pi * cut / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def whoosh(d=0.55):
    n = int(d * SR)
    t = np.linspace(0, 1, n)
    rng = np.random.default_rng(1)
    noise = rng.standard_normal(n)
    sweep = 300 + 5000 * np.sin(np.pi * t) ** 2          # filter opens then closes
    env = np.sin(np.pi * t) ** 1.5
    return _lowpass(noise, sweep) * env


def pop(d=0.09):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 30) + 300                        # quick pitch drop = bubble pop
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 45)


def tick(d=0.04):
    n = int(d * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 160)


def ding(d=0.9):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1320, 1), (1980, 0.4), (2640, 0.2)))
    return x * np.exp(-t * 5)


def room_tone(d=8.0):
    n = int(d * SR)
    rng = np.random.default_rng(2)
    x = _lowpass(rng.standard_normal(n), 180.0)
    t = np.arange(n) / SR
    x += 0.15 * np.sin(2 * np.pi * 55 * t)
    fade = np.minimum(1, np.minimum(t, d - t) / 0.5)        # loops without a click
    return x * fade


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("whoosh", whoosh), ("pop", pop), ("tick", tick), ("ding", ding), ("room_tone", room_tone)):
        _save(name, fn())
        print("wrote", name)


if __name__ == "__main__":
    main()
