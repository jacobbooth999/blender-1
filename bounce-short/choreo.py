"""Shared timeline for the 'Resonance Plate' short: ball layout, launch choreography, heights.

A speaker plate launches every ball at once. Each ball's flight time is
    T_i = Tmax * (1 - s * f_i)
where f_i in [0,1] comes from a pattern (dome, funnel, spiral, ...) and s is the spread.
Bigger spread -> landings fan out in time -> the sound turns into an arpeggio and the
balls draw a shape in the air. Ball landing order also decides its musical note.
"""
import numpy as np

FPS = 30
K = 26                 # rings (ring 0 = single centre ball)
D = 0.12               # ball spacing
BR = 0.052             # ball radius
R = (K - 1) * D
PLATE_R = R + 0.30
PLATE_TOP = 0.30
REST_Y = PLATE_TOP + BR
G = 11.5               # gravity (tuned for look, not realism)
E = 0.22               # bounce restitution
GAP = 0.16             # rest time on plate before next launch
PRE = 0.55             # rest at the start (loop seam)
TAIL = 1.45            # rest at the end (loop seam)
Q = 15                 # notes per arpeggio

# Chord pitch classes (C major, dreamy 9th chords): Cmaj9, Am9, Fmaj9, G6/9
CHORDS = [[0, 4, 7, 11, 2], [9, 0, 4, 7, 11], [5, 9, 0, 4, 7], [7, 11, 2, 4, 9]]
CHORD_ROOT = [36, 33, 41, 43]

# (pattern, spread, Tmax)
SCHEDULE = [
    ("sync",    0.00, 1.10),
    ("dome",    0.10, 1.44),
    ("funnel",  0.20, 1.44),
    ("dome",    0.32, 1.44),
    ("funnel",  0.44, 1.44),
    ("dome",    0.56, 1.44),
    ("funnel",  0.66, 1.44),
    ("spiral",  0.72, 1.44),
    ("spiral2", 0.72, 1.44),
    ("ripple",  0.70, 1.44),
    ("petal",   0.78, 1.44),
    ("dome",    0.84, 1.44),
    ("funnel",  0.86, 1.44),
    ("twist",   0.80, 1.44),
    ("saddle",  0.82, 1.44),
    ("finale",  0.00, 2.05),
]


def layout():
    xs, zs, us, ths, rings = [], [], [], [], []
    for k in range(K):
        r = k * D
        n = 1 if k == 0 else int(round(2 * np.pi * r / D))
        off = 0.5 * (k % 2)
        for j in range(n):
            th = 2 * np.pi * (j + off) / n
            xs.append(r * np.cos(th)); zs.append(r * np.sin(th))
            us.append(r / R); ths.append(th % (2 * np.pi)); rings.append(k)
    return (np.array(xs), np.array(zs), np.array(us), np.array(ths), np.array(rings))


X, Z, U, TH, RING = layout()
N = len(X)


def pattern(name):
    u, th = U, TH
    t = th / (2 * np.pi)
    if name in ("sync", "finale"):
        return np.zeros(N)
    if name == "dome":
        return u
    if name == "funnel":
        return 1 - u
    if name == "spiral":
        return (t + 0.8 * u) % 1.0
    if name == "spiral2":
        return (2 * (1 - t) - 0.8 * u) % 1.0
    if name == "ripple":
        return 0.5 - 0.5 * np.cos(3 * np.pi * u)
    if name == "petal":
        return 1 - u * (0.5 + 0.5 * np.cos(5 * th))
    if name == "twist":
        return 0.5 + 0.5 * np.sin(4 * th + 7 * u)
    if name == "saddle":
        return 0.5 + 0.5 * u ** 1.3 * np.cos(2 * th)
    raise ValueError(name)


def build():
    cyc = []
    t = PRE
    for i, (name, s, tmax) in enumerate(SCHEDULE):
        f = pattern(name)
        T = tmax * (1 - s * f)
        span = f.max() - f.min()
        q = (f - f.min()) / span if span > 1e-6 else U.copy()
        # earliest lander (highest f) -> lowest note; for sync: by radius
        note = np.round((1 - q) * (Q - 1)).astype(int) if span > 1e-6 else np.round(q * (Q - 1)).astype(int)
        cyc.append(dict(name=name, t0=t, T=T, tmax=tmax, note=note, chord=i % 4))
        t += tmax * (1 + E) + GAP + (0.25 if name == "finale" else 0)
    end = cyc[-1]["t0"] + cyc[-1]["tmax"] * (1 + E) + TAIL
    return cyc, end


CYCLES, DURATION = build()
T0S = np.array([c["t0"] for c in CYCLES])
NFRAMES = int(round(DURATION * FPS))


def chord_notes(ci):
    pcs = CHORDS[ci]
    out = [p for p in range(50, 110) if p % 12 in pcs]
    return out[:Q]


def heights(t):
    """Height of each ball above its rest position at time t."""
    ci = np.searchsorted(T0S, t, side="right") - 1
    if ci < 0:
        return np.zeros(N), -1
    c = CYCLES[ci]
    T = c["T"]
    tau = t - c["t0"]
    v = G * T / 2
    h = np.zeros(N)
    a = tau < T
    h[a] = v[a] * tau - 0.5 * G * tau ** 2
    b = (~a) & (tau < T * (1 + E))
    t2 = tau - T[b]
    h[b] = E * v[b] * t2 - 0.5 * G * t2 ** 2
    return np.maximum(h, 0), ci


def plate_offset(t):
    """Speaker-cone motion of the plate top: dip before launch, snap + ring after."""
    y = 0.0
    for c in CYCLES:
        tau = t - c["t0"]
        amp = 0.05 if c["name"] != "finale" else 0.10
        if -0.09 < tau < 0:
            x = (tau + 0.09) / 0.09
            y -= amp * x * x * (3 - 2 * x)
        elif 0 <= tau < 0.6:
            y += amp * np.exp(-tau * 14) * np.cos(tau * 45)
    return y


def landing_events():
    """(time, ball index, note midi, weight) for every landing and bounce."""
    out = []
    for c in CYCLES:
        notes = np.array(chord_notes(c["chord"]))[c["note"]]
        t_land = c["t0"] + c["T"]
        out.append((t_land, np.arange(N), notes, np.ones(N)))
        out.append((t_land + c["T"] * E, np.arange(N), notes, np.full(N, 0.22)))
    t = np.concatenate([o[0] for o in out]); idx = np.concatenate([o[1] for o in out])
    nt = np.concatenate([o[2] for o in out]); w = np.concatenate([o[3] for o in out])
    return t, idx, nt, w


if __name__ == "__main__":
    print("balls", N, "duration", round(DURATION, 2), "frames", NFRAMES)
    for c in CYCLES:
        print(f'{c["name"]:8s} t0={c["t0"]:.2f} Tmin={c["T"].min():.2f} Tmax={c["T"].max():.2f}')
