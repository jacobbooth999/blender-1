#!/usr/bin/env python3
"""Soundtrack for the shark survival short: narration lines placed on the shot
timings, an underwater score, bubbles and stamp hits. Output: audio/mix.wav
Usage: python3 build_audio.py   (needs numpy and ffmpeg)
"""
import os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR, DUR = 44100, 30.0
N = int(SR * DUR)
rng = np.random.default_rng(3)
music, sfx, vox = np.zeros(N), np.zeros(N), np.zeros(N)
T = lambda n: np.arange(n) / SR


def put(buf, t, sig, g=1.0):
    i = int(t * SR); sig = sig[: max(0, len(buf) - i)]; buf[i:i + len(sig)] += sig * g


def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if lo: X *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: X *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x))


def fade(n, a, r):
    e = np.ones(n); a, r = int(a * SR), int(r * SR); e[:a] = np.linspace(0, 1, a); e[-r:] *= np.linspace(1, 0, r); return e


def read_wav(path):
    tmp = path + '.44k.wav'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', path, '-af', 'highpass=f=60,acompressor=threshold=-18dB:ratio=2.5,volume=1.4', '-ar', str(SR), '-ac', '1', tmp], check=True)
    with wave.open(tmp) as w: x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768
    os.remove(tmp); return x


# narration: line file -> start time (matches scene.json shots)
for i, t in enumerate([0.25, 2.75, 6.4, 8.1, 12.1, 15.15, 19.3, 23.6], 1):
    put(vox, t, read_wav(os.path.join(HERE, f'l{i}.wav')))

# underwater bed: filtered noise + low drone
x = filt(rng.standard_normal(N), 40, 260); put(sfx, 0, x / np.abs(x).max() * fade(N, 1, 1.5), 0.10)
tt = T(N)
for f, g in ((55, 1), (82.4, .5), (110.3, .25)):
    music += np.sin(2 * np.pi * f * tt) * g * (1 + .2 * np.sin(2 * np.pi * .15 * tt))
music *= 0.06 * fade(N, 1.5, 1.5)


def pulse(t0, t1, every, f=55, g=.35):
    t = t0
    while t < t1:
        n = int(SR * .4); fr = f * 2 * np.exp(-T(n) * 14) + f
        put(music, t, np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-T(n) * 7), g); t += every


def pluck(t, f, g=.12):
    n = int(SR * 1.2); put(music, t, (np.sin(2 * np.pi * f * T(n)) + .3 * np.sin(4 * np.pi * f * T(n))) * np.exp(-T(n) * 3.5), g)


def stinger(t, g=.3):
    n = int(SR * 2.5); s = sum(np.sin(2 * np.pi * f * T(n)) for f in (110, 116.5, 220, 233)) / 4
    put(music, t, s * np.exp(-T(n) * 1.4), g)


def thud(t, g=.6):
    n = int(SR * .45); fr = 80 * np.exp(-T(n) * 6) + 40
    put(sfx, t, np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-T(n) * 9) + filt(rng.standard_normal(n), None, 500) * np.exp(-T(n) * 25), g)


def bubbles(t, k=8, g=.12):
    for j in range(k):
        n = int(SR * .08); f0 = rng.uniform(500, 1400)
        put(sfx, t + j * rng.uniform(.04, .12), np.sin(2 * np.pi * np.cumsum(f0 * (1 + T(n) * 6)) / SR) * np.exp(-T(n) * 40), g)


def whoosh(t, d=.4, g=.18):
    n = int(SR * d); put(sfx, t, filt(rng.standard_normal(n), 400, 2500) * np.sin(np.pi * T(n) / d) ** 2, g)


beat = 60 / 96
pulse(2.75, 6.4, beat * 2, g=.25)
pulse(6.4, 8.1, beat / 2, g=.35); stinger(6.4, .35)
pulse(8.1, 19.3, beat, g=.3)
for i, t in enumerate(np.arange(8.1, 19.3, beat)): pluck(t, [220, 261.6, 196, 220][i % 4], .07)
pulse(19.3, 23.6, beat / 2, g=.38); stinger(19.3, .3)
for t, f in ((23.6, 220), (24.8, 261.6), (26.0, 329.6), (27.1, 220), (27.7, 329.6), (28.3, 440)): pluck(t, f, .1)
for t in (0.2, 3.7, 9.1, 13.1, 16.6, 24.0, 25.2): bubbles(t)
for t in (2.75, 6.4, 8.1, 12.1, 15.15, 19.3, 23.6, 27.1): whoosh(t - .2)
for t in (8.2, 12.2, 18.0, 19.4): thud(t)
for t in (27.4, 27.9, 28.4): thud(t, .25)

env = np.convolve(np.abs(vox), np.ones(4000) / 4000, 'same')
duck = 1 - .5 * np.clip(env / env.max() * 4, 0, 1)
mix = music * duck + sfx * .8 + vox
mix[-int(SR * .6):] *= np.linspace(1, 0, int(SR * .6))
mix /= np.abs(mix).max() / .89
st = np.stack([mix + np.roll(music * duck * .1, 250), mix + np.roll(music * duck * .1, -250)], 1); st /= np.abs(st).max() / .89
with wave.open(os.path.join(HERE, 'mix.wav'), 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote mix.wav')
