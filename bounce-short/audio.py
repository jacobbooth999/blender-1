"""Synthesises the soundtrack from the same choreography: every ball landing is a
marimba/glass tick whose pitch comes from its landing order (chord tones), panned by
its x position; the plate launch is a kick; a soft pad follows the chord progression."""
import numpy as np, wave
from scipy.signal import fftconvolve, butter, sosfilt
import os
import choreo as C
import sounds
SOUND = os.environ.get('SOUND', 'marimba')
OUT = os.environ.get('OUT', 'out/audio.wav')

SR = 44100
LEN = int(C.DURATION * SR)
rng = np.random.default_rng(7)
t_ax = np.arange(int(1.6 * SR)) / SR


def mtof(m): return 440 * 2 ** ((m - 69) / 12)


def marimba(m):
    f = mtof(m)
    dec = 0.55 * (440 / f) ** 0.35
    x = (np.sin(2 * np.pi * f * t_ax) * np.exp(-t_ax / dec)
         + 0.35 * np.sin(2 * np.pi * f * 3.93 * t_ax) * np.exp(-t_ax / (dec * 0.18))
         + 0.12 * np.sin(2 * np.pi * f * 2.0 * t_ax) * np.exp(-t_ax / (dec * 0.5))
         + 0.06 * np.sin(2 * np.pi * f * 9.2 * t_ax) * np.exp(-t_ax / 0.015))
    att = np.minimum(1, t_ax / 0.0015)
    return (x * att).astype(np.float32)


click = rng.normal(0, 1, int(0.012 * SR))
click = sosfilt(butter(2, [2500, 9000], "bandpass", fs=SR, output="sos"), click)
click *= np.exp(-np.arange(len(click)) / (0.0018 * SR))

# --- landing ticks ---
t, idx, notes, w = C.landing_events()
pan = (C.X[idx] / C.R) * 0.8  # -0.8..0.8
key_t = np.round(t / 0.003).astype(np.int64)
keys = key_t * 200 + notes
uk, inv = np.unique(keys, return_inverse=True)
W = np.bincount(inv, weights=w)
PW = np.bincount(inv, weights=w * pan) / W
amp = W ** 0.33
times = (uk // 200) * 0.003
nts = uk % 200
L = np.zeros(LEN + SR * 2, np.float32); Rr = np.zeros_like(L)
for m in np.unique(nts):
    sel = nts == m
    imp = np.zeros((2, len(L)), np.float32)
    pos = (times[sel] * SR).astype(int)
    a = amp[sel]; p = PW[sel]
    np.add.at(imp[0], pos, a * np.sqrt((1 - p) / 2))
    np.add.at(imp[1], pos, a * np.sqrt((1 + p) / 2))
    s = (sounds.VOICES[SOUND](m) * (1.0 if m < 84 else 0.75)).astype(np.float32)
    L += fftconvolve(imp[0], s)[:len(L)]; Rr += fftconvolve(imp[1], s)[:len(L)]
    ck = sounds.CLICK[SOUND]
    L += ck * fftconvolve(imp[0], click)[:len(L)]; Rr += ck * fftconvolve(imp[1], click)[:len(L)]
ticks = np.stack([L, Rr])[:, :LEN]
ticks /= np.abs(ticks).max()

# --- kick on each launch ---
kick = np.zeros(LEN, np.float32)
kt = np.arange(int(0.6 * SR)) / SR
for c in C.CYCLES:
    if c["name"] == "drop":
        continue
    big = c["name"] == "finale"
    if "t0" not in c: continue
    f = 42 + 70 * np.exp(-kt / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    k = np.sin(ph) * np.exp(-kt / (0.45 if big else 0.22))
    k += 0.3 * rng.normal(0, 1, len(kt)) * np.exp(-kt / 0.004)
    i0 = int(c["t0"] * SR) - int(0.01 * SR)
    seg = kick[i0:i0 + len(k)]
    seg += (k[:len(seg)] * (1.6 if big else 1.0)).astype(np.float32)

# --- finale impact + riser ---
fin = C.CYCLES[-1]
imp_t = fin["t0"] + fin["tmax"]
boom = np.zeros(LEN, np.float32)
bt = np.arange(int(2.5 * SR)) / SR
b = np.sin(2 * np.pi * np.cumsum(35 + 60 * np.exp(-bt / 0.08)) / SR) * np.exp(-bt / 0.9)
nz = sosfilt(butter(2, 3000, "lowpass", fs=SR, output="sos"), rng.normal(0, 1, len(bt))) * np.exp(-bt / 0.35)
i0 = int(imp_t * SR)
seg = boom[i0:i0 + len(bt)]; seg += (b + 0.5 * nz)[:len(seg)].astype(np.float32)
rs = int((imp_t - fin["t0"]) * SR)
riser = sosfilt(butter(2, [400, 6000], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, rs))
riser *= np.linspace(0, 1, rs) ** 3 * 0.25
boom[int(fin["t0"] * SR):int(fin["t0"] * SR) + rs] += riser.astype(np.float32)

# --- pad following the chords ---
pad = np.zeros((2, LEN), np.float32)
tt = np.arange(LEN) / SR
starts = [c["t0"] for c in C.CYCLES] + [C.DURATION]
for i, c in enumerate(C.CYCLES):
    a, e = starts[i] - 0.15, starts[i + 1] + 0.4
    i0, i1 = max(0, int(a * SR)), min(LEN, int(e * SR))
    seg_t = tt[i0:i1] - a
    env = np.minimum(1, seg_t / 0.4) * np.minimum(1, (e - a - seg_t) / 0.5)
    root = C.CHORD_ROOT[c["chord"]]
    ns = [root, root + 12] + [p for p in range(55, 72) if p % 12 in C.CHORDS[c["chord"]]][:3]
    for j, m in enumerate(ns):
        for dt, ch in ((-0.06, 0), (0.06, 1)):
            f = mtof(m) * 2 ** (dt / 12)
            pad[ch, i0:i1] += (np.sin(2 * np.pi * f * tt[i0:i1]) * env * (0.5 if j < 2 else 0.25)).astype(np.float32)
pad /= np.abs(pad).max()
fade = np.minimum(1, tt / 0.5) * np.minimum(1, (C.DURATION - tt) / 0.6)
pad *= fade

if C.SONG is None:
    mix = 0.75 * ticks + 0.45 * kick + 0.7 * boom + 0.10 * pad
else:
    # song version: the song supplies drums + harmony; we add the landing ticks and a finale impact
    mix = 0.75 * ticks + 0.5 * boom
    mix[:, :int(0.25 * SR)] *= np.linspace(0, 1, int(0.25 * SR))
# reverb
ir_t = np.arange(int(1.8 * SR)) / SR
ir = np.stack([rng.normal(0, 1, len(ir_t)), rng.normal(0, 1, len(ir_t))]) * np.exp(-ir_t / 0.45)
ir = sosfilt(butter(1, 5000, "lowpass", fs=SR, output="sos"), ir)
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
wet = np.stack([fftconvolve(mix[ch], ir[ch])[:LEN] for ch in range(2)])
out = mix + 0.35 * wet
out = np.tanh(out / np.abs(out).max() * 1.4) / np.tanh(1.4) * 0.9
SONG_WAV = os.environ.get("SONG_WAV")
if SONG_WAV:
    with wave.open(SONG_WAV) as f:
        song = np.frombuffer(f.readframes(f.getnframes()), np.int16).reshape(-1, 2).T / 32768
    song = song[:, :LEN]; song = np.pad(song, ((0, 0), (0, LEN - song.shape[1])))
    song = song / np.abs(song).max() * 0.85
    out = song + 0.42 * out
    out = np.tanh(out * 1.1) / np.tanh(1.1) * 0.95
fo = int(0.4 * SR); out[:, -fo:] *= np.linspace(1, 0, fo)
pcm = (out.T * 32767).astype(np.int16)
with wave.open(OUT, "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm.tobytes())
print("wrote", OUT, LEN / SR)
