#!/usr/bin/env python3
"""Builds the THE HITMAN soundtrack: a synthesized tension score, sound effects
timed to scene.json, and the voice lines. Output: audio/mix.wav (44.1 kHz stereo).
Usage: python3 build_audio.py   (run from anywhere; needs numpy and ffmpeg)
"""
import os, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DUR = 93.5
N = int(SR * DUR)
rng = np.random.default_rng(7)
music = np.zeros(N)
sfx = np.zeros(N)
vox = np.zeros(N)


def T(n): return np.arange(n) / SR


def env(n, a=0.005, r=0.1):
    e = np.ones(n); ai = max(1, int(a * SR)); ri = max(1, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai); e[-ri:] *= np.linspace(1, 0, ri) if ri < n else 1
    return e


def lp_fast(x, cutoff, passes=2):
    # FFT brick-ish low-pass for long buffers
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** (2 * passes)); return np.fft.irfft(X, len(x))


def bp_fast(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (1 / (1 + (lo / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / hi) ** 4)); return np.fft.irfft(X, len(x))


def put(buf, t, sig, gain=1.0):
    i = int(t * SR)
    if i >= len(buf): return
    sig = sig[: len(buf) - i]; buf[i:i + len(sig)] += sig * gain


def read_wav(path):
    with wave.open(path) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    return x


# ---------------- sound effects ----------------
def step(heavy=False):
    n = int(SR * (0.09 if heavy else 0.06))
    x = rng.standard_normal(n) * np.exp(-T(n) * (45 if heavy else 70))
    x = bp_fast(x, 80 if heavy else 300, 900 if heavy else 2600)
    thump = np.sin(2 * np.pi * (70 if heavy else 110) * T(n)) * np.exp(-T(n) * 40)
    return x * 0.9 + thump * (0.8 if heavy else 0.3)


def steps(t0, t1, every, gain=0.35, heavy=False, jitter=0.01):
    t = t0
    while t < t1:
        put(sfx, t + rng.uniform(-jitter, jitter), step(heavy), gain * rng.uniform(.8, 1.1)); t += every


def thud(t, gain=0.9):
    n = int(SR * 0.5); f = 90 * np.exp(-T(n) * 6) + 40
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-T(n) * 9)
    x += lp_fast(rng.standard_normal(n), 400) * np.exp(-T(n) * 25) * 2
    put(sfx, t, x, gain)


def whoosh(t, dur=0.45, gain=0.25):
    n = int(SR * dur); x = rng.standard_normal(n)
    x = bp_fast(x, 400, 3000) * np.sin(np.pi * T(n) / dur) ** 2
    put(sfx, t, x, gain)


def rumble(t0, t1, gain=0.35, rise=1.0, fall=1.0):
    n = int(SR * (t1 - t0)); x = lp_fast(rng.standard_normal(n), 120)
    x += 0.4 * np.sin(2 * np.pi * 42 * T(n))
    e = np.ones(n); ri, fi = int(rise * SR), int(fall * SR)
    e[:ri] = np.linspace(0, 1, ri); e[-fi:] = np.minimum(e[-fi:], np.linspace(1, 0, fi))
    clack = np.zeros(n)
    for k in np.arange(0.3, t1 - t0 - 0.1, 0.42): i = int(k * SR); clack[i:i + 2000] += np.exp(-T(2000) * 60) * rng.standard_normal(2000) * .5
    put(sfx, t0, (x / np.abs(x).max() + clack) * e, gain)


def squeal(t, dur=0.9, gain=0.08):
    n = int(SR * dur); f = 2400 + 300 * np.sin(2 * np.pi * 3 * T(n))
    put(sfx, t, np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, .1, .3), gain)


def chime(t, notes=(880, 698), gain=0.18):
    for i, fr in enumerate(notes):
        n = int(SR * 0.6); put(sfx, t + i * 0.32, np.sin(2 * np.pi * fr * T(n)) * np.exp(-T(n) * 5), gain)


def beeps(t, k=3, gain=0.12):
    for i in range(k):
        n = int(SR * 0.12); put(sfx, t + i * 0.2, np.sign(np.sin(2 * np.pi * 1200 * T(n))) * env(n, .003, .02), gain)


def door_slam(t): thud(t, 1.0); whoosh(t - 0.15, 0.3, 0.3)


def horn(t, dur=0.75, gain=0.35):
    n = int(SR * dur); x = sum(np.sign(np.sin(2 * np.pi * fr * T(n))) for fr in (370, 466))
    put(sfx, t, lp_fast(x, 2500) * env(n, .01, .05), gain)


def bell(t, gain=0.2):
    for d in (0, 0.14):
        n = int(SR * .5); put(sfx, t + d, (np.sin(2 * np.pi * 2900 * T(n)) + .5 * np.sin(2 * np.pi * 4100 * T(n))) * np.exp(-T(n) * 9), gain)


def engine(t0, t1, gain=0.3, rev=None):
    n = int(SR * (t1 - t0)); tt = T(n)
    f = 38 + (np.clip((tt - (rev or 0)), 0, None) * 25 if rev is not None else 0)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .5 + lp_fast(rng.standard_normal(n), 300)
    e = env(n, .2, .6); put(sfx, t0, lp_fast(x, 600) * e, gain)


def ambience(t0, t1, cutoff, gain):
    n = int(SR * (t1 - t0)); x = lp_fast(rng.standard_normal(n), cutoff)
    put(sfx, t0, x / np.abs(x).max() * env(n, .3, .3), gain)


def breath(t, gain=0.12):
    n = int(SR * 1.0); x = bp_fast(rng.standard_normal(n), 500, 2500) * np.sin(np.pi * T(n)) ** 2
    put(sfx, t, x, gain)


def blip(t, f=1400, gain=0.12):
    n = int(SR * .09); put(sfx, t, np.sin(2 * np.pi * f * T(n)) * env(n, .002, .05), gain)


# --- chapter 1: station
ambience(0, 13.2, 500, 0.06)                     # crowd murmur
steps(0.05, 4.0, 0.286, 0.35)                    # runner
whoosh(3.32); thud(4.0, 1.0)                     # crash
whoosh(5.12); steps(6.1, 7.0, 0.52, 0.3, True)   # hitman starts walking
steps(7.0, 9.8, 0.27, 0.32)                      # stairs
steps(9.8, 13.2, 0.68, 0.4, True)                # calm hitman steps
# --- platform & train
rumble(13.2, 15.6, 0.45, 0.4, 0.9); squeal(14.4, 1.0); chime(15.3); beeps(16.0)
steps(13.2, 16.2, 0.29, 0.3)
thud(16.45, 0.4)                                  # doors shut
breath(16.9, 0.1); breath(17.9, 0.08)
rumble(18.6, 20.0, 0.12, 0.2, 0.2); rumble(20.0, 24.2, 0.5, 0.6, 0.6)
whoosh(20.0, .6, .3); breath(22.8, 0.1); breath(23.6, 0.08)
for k in np.arange(24.7, 28.7, 0.5): blip(k, 1300, 0.07)
thud(27.7, 0.7)
rumble(29.2, 31.0, 0.3, 0.1, 1.2); squeal(30.0, 0.8, .06); thud(31.1, 0.9)
chime(32.3); steps(32.6, 35.0, 0.23, 0.35)
# --- escalator / exit
ambience(35, 50, 350, 0.05)
steps(35.0, 39.9, 0.24, 0.35)
thud(41.1, 0.4)
steps(42.5, 46.0, 0.68, 0.4, True)
blip(43.5, 900, .1); blip(44.1, 900, .1); blip(44.7, 1500, .12)
steps(46.0, 47.3, 0.22, 0.35); door_slam(47.15); steps(48.6, 49.6, 0.3, 0.35, True)
# --- street
ambience(50, 57, 900, 0.12)
steps(50.0, 54.95, 0.21, 0.32); bell(54.35); whoosh(54.75, 0.6, 0.45); thud(54.95, 0.35)
steps(56.0, 57.0, 0.25, 0.32)
# --- alley
ambience(57, 93.5, 200, 0.04)
steps(57.0, 58.3, 0.29, 0.35); breath(58.4, 0.12); breath(59.3, 0.1)
steps(58.9, 60.0, 0.65, 0.5, True)                # footsteps behind him
steps(60.0, 61.3, 0.6, 0.55, True); steps(61.3, 63.5, 0.24, 0.5, True)
thud(61.35, 0.8)
steps(63.5, 66.0, 0.21, 0.35); steps(63.6, 66.0, 0.22, 0.45, True)
steps(66.0, 67.0, 0.21, 0.35); whoosh(66.95, .4, .3); thud(67.35, .5)
steps(67.5, 68.7, 0.25, 0.5, True)
# --- hiding (quiet)
for k in (72.6, 73.4, 74.2, 75.1): put(sfx, k, step(True), 0.7)
horn(77.35); engine(77.7, 80.8, 0.28, rev=1.3)
steps(79.1, 80.0, 0.25, 0.3)
# --- ending
steps(80.6, 81.7, 0.6, 0.45, True)
blip(83.3, 700, .08); blip(83.45, 900, .08)
thud(84.8, 0.7)
ambience(85.6, 89.5, 900, 0.07)
steps(85.9, 86.8, 0.32, 0.3); breath(88.1, 0.2)

# ---------------- score ----------------
def note(f, dur, kind='saw', gain=1.0):
    n = int(SR * dur); tt = T(n)
    if kind == 'saw': x = 2 * ((tt * f) % 1) - 1
    elif kind == 'sq': x = np.sign(np.sin(2 * np.pi * f * tt))
    else: x = np.sin(2 * np.pi * f * tt)
    return x * env(n, .004, min(.08, dur * .5)) * gain


BPM = 132; beat = 60 / BPM; s16 = beat / 4
A1, D2, E2, F2, C2, G1 = 55.0, 73.42, 82.41, 87.31, 65.41, 49.0
prog = [A1, A1, F2 / 2 * 2, E2]  # bars cycle A A F E (bass)
def ostinato(t0, t1, gain=0.12, bright=1.0):
    seg_ = np.zeros(int((t1 - t0) * SR) + SR)
    t = 0.0; i = 0
    while t < t1 - t0:
        bar = int(t / (beat * 4)) % 4; root = prog[bar]
        f = root * (2 if i % 4 == 2 else 1)
        put(seg_, t, note(f, s16 * .9, 'saw', 1.0)); t += s16; i += 1
    seg_ = lp_fast(seg_, 380 * bright)
    put(music, t0, seg_[: int((t1 - t0) * SR)] * env(int((t1 - t0) * SR), .4, .4), gain)


def kicks(t0, t1, every, gain=0.4):
    t = t0
    while t < t1:
        n = int(SR * .35); f = 120 * np.exp(-T(n) * 18) + 45
        put(music, t, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-T(n) * 8), gain); t += every


def hats(t0, t1, gain=0.05):
    t = t0
    while t < t1:
        n = int(SR * .04); put(music, t, bp_fast(rng.standard_normal(n), 6000, 12000) * np.exp(-T(n) * 120), gain); t += beat / 2


def drone(t0, t1, f=A1, gain=0.12):
    n = int((t1 - t0) * SR); tt = T(n)
    x = np.sin(2 * np.pi * f * tt) + .5 * np.sin(2 * np.pi * f * 1.5 * tt) + .3 * np.sin(2 * np.pi * f * 2.003 * tt)
    put(music, t0, x * env(n, 1.0, 1.2) * (1 + .15 * np.sin(2 * np.pi * .2 * tt)), gain)


def heartbeat(t0, t1, every=0.85, gain=0.35):
    t = t0
    while t < t1:
        for d, g in ((0, 1), (0.2, .7)):
            n = int(SR * .25); f = 60 * np.exp(-T(n) * 10) + 35
            put(music, t + d, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-T(n) * 14) * g, gain)
        t += every


def stinger(t, gain=0.25):
    n = int(SR * 2.2); tt = T(n)
    x = sum(np.sin(2 * np.pi * f * tt) for f in (110, 116.5, 220, 233))  # minor-second cluster
    put(music, t, x * np.exp(-tt * 1.6) / 4, gain)


def pad(t0, dur, freqs, gain=0.1):
    n = int(SR * dur); tt = T(n)
    x = sum(np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * f * 2.01 * tt) for f in freqs) / len(freqs)
    put(music, t0, x * env(n, 1.0, 1.5), gain)


drone(0, 24.5, A1, 0.10)
ostinato(0.0, 13.2, 0.10, .8); kicks(0, 13.2, beat * 2, .25)
stinger(5.2, .3)
ostinato(13.2, 20.0, 0.12, 1.0); kicks(13.2, 20.0, beat, .3); hats(13.2, 20.0)
stinger(18.6, .35)
drone(20.0, 29.5, D2 / 2, 0.10); heartbeat(20.0, 24.2, 0.9, .25)
ostinato(24.2, 35.0, 0.12, 1.1); kicks(24.2, 35.0, beat, .3); hats(26.0, 35.0)
stinger(31.1, .4)
ostinato(35.0, 50.0, 0.14, 1.4); kicks(35.0, 50.0, beat, .35); hats(35.0, 50.0, .06)
stinger(40.4, .35); drone(35, 50, A1, .08)
ostinato(50.0, 68.2, 0.15, 1.8); kicks(50.0, 68.2, beat, .38); hats(50.0, 68.2, .07)
stinger(61.35, .4); drone(50, 68.5, E2 / 2, .08)
drone(68.2, 77.4, A1 / 1, 0.09); heartbeat(68.2, 77.3, 0.75, .32)
stinger(77.35, .3)
ostinato(78.6, 80.8, 0.12, 1.6); kicks(78.6, 80.6, beat, .3)
drone(80.6, 85.6, F2 / 2, 0.09); stinger(80.6 + 1.3, .25)
pad(85.6, 5.0, (220, 261.6, 329.6), 0.12)                 # A minor -> release
pad(89.8, 3.7, (110, 164.8, 220), 0.14); kicks(90.1, 90.2, 1, .7); stinger(90.1, .3)

# ---------------- voices ----------------
def ff_voice(src, dst, filt):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-af', filt, '-ar', str(SR), '-ac', '1', dst], check=True)

ff_voice(os.path.join(HERE, 'narr1_ryan.wav'), os.path.join(HERE, '.narr.wav'), 'highpass=f=70,acompressor=threshold=-18dB:ratio=3,volume=1.6')
ff_voice(os.path.join(HERE, 'hitman_line.wav'), os.path.join(HERE, '.hit.wav'), 'asetrate=22050*0.84,aresample=44100,highpass=f=60,lowpass=f=3400,acompressor=threshold=-20dB:ratio=4,volume=1.8')
put(vox, 0.4, read_wav(os.path.join(HERE, '.narr.wav')))
put(vox, 83.6, read_wav(os.path.join(HERE, '.hit.wav')))
for p in ('.narr.wav', '.hit.wav'): os.remove(os.path.join(HERE, p))

# ---------------- mix ----------------
v_env = lp_fast(np.abs(vox), 6)
duck = 1 - 0.55 * np.clip(v_env / (v_env.max() + 1e-9) * 4, 0, 1)
mix = music * 0.9 * duck + sfx * 0.8 + vox * 1.0
fade = int(SR * 0.6); mix[-fade:] *= np.linspace(1, 0, fade)
mix /= max(1e-9, np.abs(mix).max()) / 0.89
L = mix + np.roll(music * duck * 0.08, 300); R = mix + np.roll(music * duck * 0.08, -300)
st = np.stack([L, R], 1); st /= np.abs(st).max() / 0.89
out = os.path.join(HERE, 'mix.wav')
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', out, f'{DUR}s')
