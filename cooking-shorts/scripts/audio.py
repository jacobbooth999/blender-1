"""Synthesised soundtrack (gentle plucked music + foley) for each cooking short."""
import sys, wave
import numpy as np

SR = 44100
FPS = 24
rng = np.random.default_rng(3)


def t2s(frame):
    return int((frame - 1) / FPS * SR)


def bandnoise(n, lo, hi):
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    mask = ((f >= lo) & (f <= hi)).astype(float)
    # soft edges
    mask = np.convolve(mask, np.ones(9) / 9, mode='same')
    y = np.fft.irfft(X * mask, n)
    return y / (np.abs(y).max() + 1e-9)


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def add(buf, sig, at, gain=1.0):
    if at < 0:
        sig = sig[-at:]
        at = 0
    end = min(len(buf), at + len(sig))
    if end > at:
        buf[at:end] += sig[:end - at] * gain


# ------------------------------------------------------------------ foley
def sizzle_bed(n, intensity):
    """intensity: array per-sample 0..1"""
    hiss = bandnoise(n, 3000, 12000) * 0.25
    crack = np.zeros(n)
    k = int(n / SR * 90)
    pos = rng.integers(0, n - 2000, k)
    for p in pos:
        L = rng.integers(60, 400)
        c = rng.standard_normal(L) * env_exp(L, 0.002)
        crack[p:p + L] += c * rng.uniform(0.2, 1.0)
    crack = np.diff(np.concatenate([[0], crack]))  # brighten
    flutter = 0.6 + 0.4 * np.abs(bandnoise(n, 2, 14))
    return (hiss * flutter + crack * 0.8) * intensity


def burst(dur=0.6, lo=2000, hi=11000, tau=0.25):
    n = int(dur * SR)
    return bandnoise(n, lo, hi) * env_exp(n, tau) * np.minimum(1, np.arange(n) / 300)


def thud(freq=110, dur=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + 1.5 * np.exp(-t * 40))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.05)
    click = bandnoise(n, 2000, 8000) * env_exp(n, 0.004) * 0.6
    return s + click


def crack():
    n = int(0.12 * SR)
    s = np.zeros(n)
    for i in range(5):
        p = int(rng.uniform(0, 0.08) * SR)
        L = 400
        s[p:p + L] += bandnoise(L, 1500, 9000) * env_exp(L, 0.003) * rng.uniform(0.4, 1)
    return s


def clink():
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((2630, 0.5), (3870, 0.35), (5210, 0.25), (6900, 0.12)))
    return s * env_exp(n, 0.07)


def plop(f0=380, dur=0.15):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 2.0 * t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * np.arange(n) / n) ** 2


def squish(dur=0.45):
    n = int(dur * SR)
    s = bandnoise(n, 200, 2500) * np.sin(np.pi * np.arange(n) / n) ** 1.5
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * np.arange(n) / SR * rng.uniform(18, 30))
    return s * mod


def pour(dur):
    n = int(dur * SR)
    s = bandnoise(n, 300, 3000) * 0.5
    bub = np.zeros(n)
    for p in rng.integers(0, max(1, n - 3000), int(dur * 25)):
        b = plop(rng.uniform(500, 1400), rng.uniform(0.03, 0.07))
        bub[p:p + len(b)] += b * rng.uniform(0.2, 0.6)
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.08 * SR))
    return (s + bub) * fade


def whoosh(dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / n
    s = bandnoise(n, 400, 4000) * np.sin(np.pi * t) ** 2
    return s * 0.6


def tick():
    n = int(0.03 * SR)
    return bandnoise(n, 3000, 10000) * env_exp(n, 0.004)


def chime(base=1568):
    out = np.zeros(int(1.4 * SR))
    for i, m in enumerate((1.0, 1.25, 1.5, 2.0)):
        n = int(1.0 * SR)
        t = np.arange(n) / SR
        s = (np.sin(2 * np.pi * base * m * t) + 0.3 * np.sin(4 * np.pi * base * m * t)) * env_exp(n, 0.35)
        add(out, s, int(i * 0.07 * SR), 0.5)
    return out


def boop(f0=700):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.8 * t / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.04)


def scrape(dur):
    n = int(dur * SR)
    s = bandnoise(n, 1500, 7000)
    rot = 0.55 + 0.45 * np.sin(2 * np.pi * np.arange(n) / SR * 2.2) ** 2
    grain = 0.7 + 0.3 * np.abs(bandnoise(n, 20, 80))
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.15 * SR))
    return s * rot * grain * fade


def crunch():
    n = int(0.25 * SR)
    s = np.zeros(n)
    for _ in range(14):
        p = int(rng.uniform(0, 0.15) * SR)
        L = int(rng.uniform(0.004, 0.015) * SR)
        s[p:p + L] += bandnoise(L, 1200, 9000) * env_exp(L, 0.004) * rng.uniform(0.3, 1.0)
    add(s, thud(140, 0.15), 0, 0.7)
    return s


def sprinkle(f0, f1, buf, gain=0.25):
    for _ in range(int((f1 - f0) * 1.2)):
        add(buf, tick(), t2s(rng.uniform(f0, f1)), gain * rng.uniform(0.3, 1))


# ------------------------------------------------------------------ music
def pluck(freq, dur=1.6, bright=0.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + bright * np.sin(4 * np.pi * freq * t) * np.exp(-t * 6) + 0.15 * np.sin(6 * np.pi * freq * t) * np.exp(-t * 9)
    a = np.minimum(1, t / 0.006)
    return s * a * np.exp(-t * 2.6)


def music(n, bpm=84, key_shift=0):
    out = np.zeros(n)
    beat = 60 / bpm
    def hz(m):
        return 440 * 2 ** ((m - 69 + key_shift) / 12)
    chords = [(60, 64, 67, 71), (57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 65)]
    melody = [76, 74, 72, 74, 76, 79, 76, 74, 72, 71, 72, 74, 72, 69, 71, 72]
    t = 0.0
    i = 0
    while t * SR < n:
        ch = chords[(i // 8) % 4]
        note = ch[[0, 2, 1, 3, 2, 1, 3, 2][i % 8]]
        add(out, pluck(hz(note - 12), 1.4, 0.3), int(t * SR), 0.18)
        if i % 8 == 0:
            add(out, pluck(hz(ch[0] - 24), 2.4, 0.2), int(t * SR), 0.22)
        if i % 2 == 0:
            add(out, pluck(hz(melody[(i // 2) % len(melody)]), 1.0, 0.5), int(t * SR), 0.12)
        t += beat / 2
        i += 1
    return out


# ------------------------------------------------------------------ per video
def build(video, frames):
    n = int(frames / FPS * SR) + SR // 2
    fx = np.zeros(n)
    inten = np.zeros(n)

    def ramp(f0, f1, v0, v1):
        a, b = t2s(f0), min(n, t2s(f1))
        inten[a:b] = np.linspace(v0, v1, b - a)

    if video == 'v1':
        starts = [24, 66, 108, 150]
        ramp(1, 38, 0.15, 0.15); ramp(38, 200, 0.4, 0.8); ramp(200, frames + 12, 0.8, 0.7)
        for s in starts:
            add(fx, whoosh(0.3), t2s(s - 22), 0.25)
            add(fx, crack(), t2s(s - 4), 0.7)
            add(fx, crack(), t2s(s), 0.9)
            add(fx, plop(300, 0.12), t2s(s + 12), 0.4)
            add(fx, burst(0.9, 2500, 11000, 0.35), t2s(s + 14), 0.55)
            add(fx, boop(800), t2s(s + 44), 0.25)
        sprinkle(330, 385, fx, 0.18)
        add(fx, chime(1568), t2s(420), 0.25)
    elif video == 'v2':
        ramp(1, frames + 12, 0.75, 0.85)
        for start in (100, 290):
            for i in range(5):
                f = start + i * 16
                add(fx, clink(), t2s(f + 4), 0.28)
                add(fx, whoosh(0.2), t2s(f + 5), 0.12)
                add(fx, burst(0.5, 2500, 11000, 0.2), t2s(f + 12), 0.5)
        add(fx, chime(1318), t2s(440), 0.22)
    elif video == 'v3':
        cut = 336
        ramp(1, 12, 0.1, 0.1); ramp(12, cut, 0.9, 0.85); ramp(cut, cut + 6, 0.5, 0.0)
        add(fx, burst(1.4, 2000, 11000, 0.5), t2s(12), 0.8)
        add(fx, thud(90, 0.2), t2s(12), 0.5)
        sprinkle(24, 76, fx, 0.15)
        add(fx, clink(), t2s(194), 0.3)
        add(fx, whoosh(0.35), t2s(196), 0.25)
        add(fx, burst(1.2, 2000, 11000, 0.45), t2s(206), 0.8)
        add(fx, plop(260, 0.15), t2s(245), 0.4); add(fx, burst(1.5, 1500, 8000, 0.6), t2s(246), 0.4)
        for f in (259, 265, 272):
            add(fx, plop(420, 0.08), t2s(f), 0.25)
        KF = cut + 30
        for j in range(6):
            f = KF + j * 26
            add(fx, scrape(0.4), t2s(f + 4), 0.12)
            add(fx, thud(120, 0.16), t2s(f + 14), 0.6)
        sprinkle(KF + 6 * 26 + 10, KF + 6 * 26 + 40, fx, 0.15)
        add(fx, chime(1568), t2s(540), 0.22)
    elif video == 'v4':
        add(fx, bandnoise(t2s(38), 60, 400) * 0.3, t2s(1), 0.5)
        for f in (56, 88):
            add(fx, whoosh(0.25), t2s(f - 8), 0.2)
            add(fx, thud(130, 0.16), t2s(f + 4), 0.6)
            add(fx, squish(0.3), t2s(f + 4), 0.35)
        add(fx, whoosh(0.5), t2s(106), 0.3)
        for i in range(3):
            S = 130 + i * 75
            add(fx, whoosh(0.3), t2s(S), 0.2)
            add(fx, plop(320, 0.1), t2s(S + 18), 0.35)
            add(fx, clink(), t2s(S + 30), 0.12)
            add(fx, squish(0.6), t2s(S + 26), 0.55)
            add(fx, pour(26 / FPS + 0.1), t2s(S + 28), 0.45)
            add(fx, whoosh(0.3), t2s(S + 62), 0.18)
            add(fx, plop(200, 0.1), t2s(S + 74), 0.3)
        add(fx, whoosh(0.5), t2s(356), 0.3)
        add(fx, plop(900, 0.1), t2s(392), 0.35)
        add(fx, tick(), t2s(418), 0.5)
        add(fx, chime(1568), t2s(424), 0.28)
    elif video == 'v5':
        add(fx, thud(110, 0.2), t2s(12), 0.6)
        add(fx, whoosh(0.3), t2s(24), 0.2)
        add(fx, scrape(210 / FPS), t2s(36), 0.22)
        for f in (272, 300):
            add(fx, whoosh(0.25), t2s(f - 8), 0.2)
            add(fx, crunch(), t2s(f + 4), 0.7)
        for k in range(8):
            add(fx, boop(500 + 40 * k), t2s(324 + 20 + 4 * k), 0.22)
        add(fx, chime(1760), t2s(384), 0.25)

    fx += sizzle_bed(n, inten) * 0.35
    key_shift = {'v1': 0, 'v2': 2, 'v3': -3, 'v4': 5, 'v5': 7}[video]
    mus = music(n, bpm=84, key_shift=key_shift)
    fade = np.ones(n)
    fl = int(1.0 * SR)
    fade[-fl:] = np.linspace(1, 0, fl)
    fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
    mix = (fx * 0.9 + mus * 0.55) * fade
    mix = np.tanh(mix * 1.1) * 0.85
    st = np.stack([mix, mix], axis=1)
    return (st * 32767).astype(np.int16)


if __name__ == '__main__':
    video, frames, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    data = build(video, frames)
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("wrote", out)
