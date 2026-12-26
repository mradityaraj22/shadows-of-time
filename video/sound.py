"""Original ambient score, made from sine waves and filtered noise. No samples. python video/sound.py OUT.wav"""
import sys
import wave

import numpy as np

SR, T = 48000, 84.0
n = int(SR * T)
t = np.arange(n) / SR
rng = np.random.default_rng(1)
L, R = np.zeros(n), np.zeros(n)


def env(a, b, up, down):
    return np.clip((t - a) / up, 0, 1) ** 2 * np.clip((b - t) / down, 0, 1) ** 2


def pad(freqs, a, b, gain, up=3.0, down=3.5):
    e = env(a, b, up, down) * gain
    for k, f in enumerate(freqs):
        for h, g in ((1, 1), (2, 0.28), (3, 0.10), (4, 0.04)):
            for side, det in ((L, 1 - 0.0011), (R, 1 + 0.0011)):
                wob = 1 + 0.12 * np.sin(2 * np.pi * (0.07 + 0.013 * k) * t + k + (side is R))
                side += e * g * wob * np.sin(2 * np.pi * f * h * det * t + k * 1.7) / len(freqs)


def pluck(at, f, gain, pan=0.5, decay=3.2):
    """A soft string: harmonics that die away, high ones faster."""
    i = int(at * SR)
    u = np.arange(min(n - i, int(6 * SR))) / SR
    s = sum(np.exp(-u * (1 + 0.55 * h) / decay * 1.6) * np.sin(2 * np.pi * f * h * u * (1 + 0.0002 * h * h)) / h**1.35 for h in range(1, 9))
    s *= np.clip(u / 0.006, 0, 1) * gain
    L[i:i + len(u)] += s * np.cos(pan * np.pi / 2)
    R[i:i + len(u)] += s * np.sin(pan * np.pi / 2)


def boom(at, gain):
    i = int(at * SR)
    u = np.arange(min(n - i, int(4 * SR))) / SR
    s = np.sin(2 * np.pi * (46 * u + 14 * (1 - np.exp(-u * 9)) / 9)) * np.exp(-u * 1.35) * np.clip(u / 0.012, 0, 1) * gain
    L[i:i + len(u)] += s
    R[i:i + len(u)] += s


D2, A2, D3, F3, G3, A3, Bb3, C4, D4, E4, F4, A4 = 73.42, 110.0, 146.83, 174.61, 196.0, 220.0, 233.08, 261.63, 293.66, 329.63, 349.23, 440.0
pad((D2, A2), 0, 84, 0.20, 4, 5)
pad((D3, A3, F3), 0, 18.5, 0.13)
pad((D3, G3, Bb3), 17, 31.8, 0.13)
pad((F3, A3, C4), 22, 31.8, 0.07)
pad((D3, F3, A3), 30.5, 39, 0.12)
pad((Bb3 / 2, D3, F3), 37.5, 49.5, 0.17)
pad((D4, F4), 41, 49, 0.05)
pad((G3, Bb3, D4), 48, 56, 0.09)
pad((A2, E4 / 2, C4 / 2), 54, 65, 0.13)
pad((D3, A3, D4), 63.5, 84, 0.16, 3, 5)
pad((F4, A4), 64, 80, 0.035)
for at, f, p in ((0.9, D4, .4), (2.6, A3, .6), (4.7, F4, .5), (8.6, D4, .3), (10.3, G3, .7), (12.1, A3, .5), (14.3, F4, .5), (15.9, E4, .6), (18.1, D4, .4), (20.0, A3, .6),
                 (31.7, F3, .5), (34.7, D3, .4), (48.9, G3, .5), (51.5, Bb3, .6), (55.3, A3, .4), (57.0, C4, .6), (59.4, E4, .5), (64.7, D4, .5), (66.3, A3, .4), (69.6, F4, .6),
                 (74.1, A3, .4), (76.2, D4, .6), (79.2, D3, .5), (79.7, A3, .5), (80.2, D4, .5)):
    pluck(at, f, 0.085, p)
for k in range(17):                                   # light ticks as the search runs through the century
    pluck(22.3 + 0.3 * k, (A3, C4, D4, F4)[k % 4] * (2 if k % 5 == 4 else 1), 0.030, 0.2 + 0.6 * (k % 3) / 2, 1.2)
for at, g in ((0.2, 0.30), (22.0, 0.28), (31.2, 0.32), (38.3, 0.34), (45.6, 0.36), (64.2, 0.38), (78.9, 0.30)):
    boom(at, g)
# Air: slow filtered noise.
spec = np.fft.rfft(rng.normal(size=n))
f = np.fft.rfftfreq(n, 1 / SR)
air = np.fft.irfft(spec * np.exp(-((np.log(np.maximum(f, 1)) - np.log(420)) ** 2) / 0.9), n)
air *= 0.012 / air.std() * (0.6 + 0.4 * np.sin(2 * np.pi * t / 17))
L += air
R += np.roll(air, 900)
# Room: a short synthetic reverb.
m = int(2.8 * SR)
out = []
for k, x in enumerate((L, R)):
    ir = np.random.default_rng(5 + k).normal(size=m) * np.exp(-np.arange(m) / SR * 2.6)
    size = 1 << int(np.ceil(np.log2(n + m)))
    H = np.fft.rfft(ir, size) * np.exp(-np.fft.rfftfreq(size, 1 / SR) / 3800)
    wet = np.fft.irfft(np.fft.rfft(x, size) * H, size)[:n]
    out.append(x + 0.42 * wet / wet.std() * x.std())
x = np.stack(out, 1) * env(-1, T, 1, 2.2)[:, None]
x = np.tanh(x / np.abs(x).max() * 1.15) * 0.8
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((x * 32767).astype("<i2").tobytes())
