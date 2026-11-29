"""Sound for the square real-physics short: every simulated impact makes a sound.
Plate impacts = water droplets (louder for harder hits, pitch from the ball's grid position,
chord changes every 4 s); ball-ball hits = tiny glassy clicks; the final thump = a soft boom."""
import numpy as np, wave
from scipy.signal import fftconvolve, butter, sosfilt
import square as SQ, sounds, choreo as C

SR = 44100
LEN = int(SQ.DURATION * SR)
rng = np.random.default_rng(4)
fr, it, ii, iv, ik = SQ.load()
gx = ii % SQ.NG; gz = ii // SQ.NG
L = np.zeros(LEN + 2 * SR); R = np.zeros_like(L)
x0 = fr[0, :, 0]
# plate impacts: droplets
sel = ik == 0
chord = (it[sel] // 4.0).astype(int) % 4
idx = ((gx[sel] + gz[sel]) * 7 // 5) % C.Q
amp = np.minimum(1.0, iv[sel] / 3.0) ** 1.3
pan = np.clip(x0[ii[sel]] / SQ.A_IN, -1, 1) * 0.7
keys = np.round(it[sel] / 0.004).astype(np.int64) * 1000 + chord * 100 + idx
uk, inv = np.unique(keys, return_inverse=True)
W = np.bincount(inv, weights=amp)
PW = np.bincount(inv, weights=amp * pan) / np.maximum(W, 1e-9)
tt = (uk // 1000) * 0.004; ch = (uk // 100) % 10; nn = uk % 100
A = W ** 0.6
cache = {}
for t, c, n, a, p in zip(tt, ch, nn, A, PW):
    m = C.chord_notes(int(c))[int(n)]
    if m not in cache: cache[m] = sounds.droplet(m).astype(np.float32)
    s = cache[m]
    i = int(t * SR)
    L[i:i + len(s)] += s * a * np.sqrt((1 - p) / 2); R[i:i + len(s)] += s * a * np.sqrt((1 + p) / 2)
# ball-ball clicks
nck = int(0.02 * SR); tk = np.arange(nck) / SR
for t, v in zip(it[~sel], iv[~sel]):
    f = rng.uniform(3000, 5200)
    s = (np.sin(2 * np.pi * f * tk) * np.exp(-tk / 0.004)) * min(1.0, v / 2.5) * 0.25
    i = int(t * SR); p = rng.uniform(-0.6, 0.6)
    L[i:i + nck] += s * np.sqrt((1 - p) / 2); R[i:i + nck] += s * np.sqrt((1 + p) / 2)
# final thump
bt = np.arange(int(1.5 * SR)) / SR
boom = np.sin(2 * np.pi * np.cumsum(40 + 50 * np.exp(-bt / 0.06)) / SR) * np.exp(-bt / 0.5)
i = int(SQ.TP * SR); L[i:i + len(bt)] += boom * 2.0; R[i:i + len(bt)] += boom * 2.0
mix = np.stack([L, R])[:, :LEN]
ir_t = np.arange(int(1.8 * SR)) / SR
ir = np.stack([rng.normal(0, 1, len(ir_t)), rng.normal(0, 1, len(ir_t))]) * np.exp(-ir_t / 0.45)
ir = sosfilt(butter(1, 5000, "lowpass", fs=SR, output="sos"), ir)
ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
wet = np.stack([fftconvolve(mix[c], ir[c])[:LEN] for c in range(2)])
out = mix + 0.3 * wet
out = np.tanh(out / np.abs(out).max() * 1.6) / np.tanh(1.6) * 0.92
fo = int(0.5 * SR); out[:, -fo:] *= np.linspace(1, 0, fo)
with wave.open("out/square_audio.wav", "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((out.T * 32767).astype(np.int16).tobytes())
print("wrote out/square_audio.wav")
