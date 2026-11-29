"""Crisp ASMR soap-cutting sound design, synthesised at 48 kHz from the timeline events."""
import numpy as np, wave
from scipy.signal import butter, sosfilt, fftconvolve
import timeline as TL

SR = 48000
LEN = int(TL.DURATION * SR)
rng = np.random.default_rng(11)
out = np.zeros((2, LEN + SR))


def bp(x, lo, hi, order=3):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def add(sig, t, pan=0.0, gain=1.0):
    i = int(t * SR)
    if i >= LEN or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    n = min(len(sig), out.shape[1] - i)
    gl, gr = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    out[0, i:i + n] += sig[:n] * gain * gl
    out[1, i:i + n] += sig[:n] * gain * gr


def env_adsr(n, a, r):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na) ** 0.7
    e[-nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


grain = rng.normal(0, 1, int(0.0012 * SR)) * np.exp(-np.arange(int(0.0012 * SR)) / (0.00025 * SR))


def cut_sound(dur, size, horizontal=False):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    depth = np.minimum(1, tt / dur)
    e = env_adsr(n, 0.012, 0.012) * (0.75 + 0.35 * depth)
    # crunch: Poisson grains with log-normal amplitudes
    rate = (1700 if not horizontal else 900) * (1.0 + 0.15 * np.log10(size / 10 + 1))
    imp = np.zeros(n)
    k = rng.poisson(rate * dur)
    pos = rng.integers(0, n, k)
    amp = rng.lognormal(0, 0.7, k)
    np.add.at(imp, pos, amp)
    crunch = fftconvolve(imp, grain)[:n]
    bright = 1.0 + 0.25 * np.log10(size / 10)
    crunch = bp(crunch, 1800 * bright, min(15000, 11000 * bright))
    # slow wobble in crunch density, like the blade catching
    wob = 0.75 + 0.25 * np.sin(2 * np.pi * rng.uniform(9, 16) * tt + rng.uniform(0, 6))
    crunch *= e * wob
    # friction hiss
    hiss = bp(rng.normal(0, 1, n), 2800, 9000) * e * (0.55 if horizontal else 0.35)
    body = lp(rng.normal(0, 1, n), 700) * e * 0.25
    x = crunch / (np.abs(crunch).max() + 1e-9) * 0.8 + hiss / (np.abs(hiss).max() + 1e-9) * 0.25 + body * 0.6
    # entry snap
    sn = int(0.004 * SR)
    snap = hp(rng.normal(0, 1, sn), 3000) * np.exp(-np.arange(sn) / (0.0008 * SR))
    x[:sn] += snap * 0.9
    return x


def board_tap():
    n = int(0.12 * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 240 * tt) * np.exp(-tt / 0.03) * 0.7
         + np.sin(2 * np.pi * 1150 * tt) * np.exp(-tt / 0.010) * 0.35
         + np.sin(2 * np.pi * 2900 * tt) * np.exp(-tt / 0.004) * 0.2)
    c = hp(rng.normal(0, 1, n), 2500) * np.exp(-tt / 0.0012) * 0.5
    return (x + c) * np.minimum(1, tt / 0.0004)


def tick(freq=3200, body=750, g=1.0):
    n = int(0.05 * SR); tt = np.arange(n) / SR
    x = (np.sin(2 * np.pi * body * tt) * np.exp(-tt / 0.012) * 0.5
         + np.sin(2 * np.pi * freq * tt) * np.exp(-tt / 0.004) * 0.4
         + hp(rng.normal(0, 1, n), 4000) * np.exp(-tt / 0.0008) * 0.4)
    return x * g


def whoosh(dur, lo=300, hi=1600):
    n = int(dur * SR); tt = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    out_ = np.zeros(n)
    seg = int(0.02 * SR)
    for i in range(0, n, seg):  # sweeping band
        fc = lo + (hi - lo) * (0.5 - 0.5 * np.cos(np.pi * i / n))
        out_[i:i + seg] = bp(x[max(0, i - 2048):i + seg], fc * 0.6, fc * 1.6, 2)[-len(x[i:i + seg]):]
    return out_ * np.sin(np.pi * tt / dur) ** 2


def land_sound(th, first):
    """slice tipping onto the table / onto the previous slice: thick = soapy tock, thin = light tap"""
    n = int(0.10 * SR); tt = np.arange(n) / SR
    w = min(1.0, th / 0.09)                       # 1 = thick slice, ~0.1 = paper thin
    f1 = 330 + 520 * (1 - w)
    x = (np.sin(2 * np.pi * f1 * tt) * np.exp(-tt / (0.010 + 0.022 * w)) * (0.4 + 0.6 * w)
         + np.sin(2 * np.pi * f1 * 2.6 * tt) * np.exp(-tt / 0.006) * 0.3
         + bp(rng.normal(0, 1, n), 1500, 9000) * np.exp(-tt / (0.0015 + 0.002 * w)) * 0.6)
    return x * (1.0 if not first else 1.2) * (0.5 + 0.5 * w)


for ev in TL.sound_events():
    if ev["kind"] == "cut":
        dur = ev["t_end"] - ev["t"]
        add(cut_sound(dur, ev["n"]), ev["t"], 0.0, 0.9)
        add(whoosh(max(0.05, ev["t"] - ev["approach"]), 500, 2500) * 0.05, ev["approach"], 0.0)
        add(board_tap(), ev["t_end"], -0.05, 0.45)
    elif ev["kind"] == "land":
        add(land_sound(ev["th"], ev["first"]), ev["t"], 0.35, 0.8)
    elif ev["kind"] == "whoosh":
        add(whoosh(ev["dur"]) * 0.22, ev["t"], 0.2)

# quiet room tone so it never drops to digital silence
room = lp(rng.normal(0, 1, (2, out.shape[1])), 3000) * 0.0025
out += room
# tiny dry room: short early reflections
ir_n = int(0.18 * SR); it = np.arange(ir_n) / SR
ir = np.stack([rng.normal(0, 1, ir_n), rng.normal(0, 1, ir_n)]) * np.exp(-it / 0.045)
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
wet = np.stack([fftconvolve(out[c], ir[c])[:out.shape[1]] for c in range(2)])
mix = hp(out + 0.10 * wet, 35)
mix = mix[:, :LEN]
mix = mix / np.abs(mix).max()
mix = np.tanh(mix * 1.6) / np.tanh(1.6) * 0.95
fo = int(0.4 * SR); mix[:, -fo:] *= np.linspace(1, 0, fo)
import os; os.makedirs("out", exist_ok=True)
with wave.open("out/audio.wav", "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((mix.T * 32767).astype(np.int16).tobytes())
print("wrote out/audio.wav", LEN / SR)
