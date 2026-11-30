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
G = 9.4                # gravity (tuned for look, not realism)
E = 0.45               # restitution for the finale's dying bounces
P = 1.6                # beat: every ball is back on the plate exactly every P seconds
PRE = 0.55             # rest at the start (loop seam)
TAIL = 0.6            # rest at the end (loop seam)
Q = 15                 # notes per arpeggio

# Chord pitch classes (C major, dreamy 9th chords): Cmaj9, Am9, Fmaj9, G6/9
CHORDS = [[0, 4, 7, 11, 2], [9, 0, 4, 7, 11], [5, 9, 0, 4, 7], [7, 11, 2, 4, 9]]
CHORD_ROOT = [36, 33, 41, 43]

# (pattern, spread, period). Ball flight = period*(1 - spread*f); it then rebounds straight
# back up with a hop that fills the rest of the period, so nothing ever sits still.
SCHEDULE = [
    ("sync",    0.00, 1.20),
    ("dome",    0.10, P),
    ("funnel",  0.20, P),
    ("dome",    0.32, P),
    ("funnel",  0.44, P),
    ("dome",    0.56, P),
    ("funnel",  0.66, P),
    ("ripple",  0.70, P),
    ("donut",   0.75, P),
    ("alt",     0.60, P),
    ("ripple2", 0.75, P),
    ("volcano", 0.80, P),
    ("dome",    0.84, P),
    ("funnel",  0.86, P),
    ("alt2",    0.72, P),
    ("donut",   0.85, P),
    ("ripple",  0.86, P),
    ("finale",  0.00, 2.05),  # big launch, then natural decaying bounces
]


import os, json
PROFILE = os.environ.get("PROFILE", "default")
SONG = None
if PROFILE == "song":
    # Beat-synced version: every launch is a bar downbeat, every landing lands on a
    # 16th note of the song's grid, ticks use the song key's major pentatonic.
    SONG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "song", "song_config.json")))
    P = SONG["bar"]
    G = 24.0 / P ** 2          # apex ~3 units for a one-bar flight
    PRE = SONG["bar0"] - SONG["t_start"]
    E = 0.5                    # finale hops halve: 1/2, 1/4, 1/8 bar ... stay on the grid
    PENTA = [8, 10, 0, 3, 5]   # Ab major pentatonic
    CHORDS = [PENTA] * 4
    SCHEDULE = [
        ("sync",    0 / 16, P),
        ("dome",    4 / 16, P),
        ("funnel",  6 / 16, P),
        ("dome",    8 / 16, P),
        ("funnel", 10 / 16, P),
        ("ripple", 12 / 16, P),
        ("donut",  12 / 16, P),
        ("alt",     8 / 16, P),
        ("dome",   14 / 16, P),
        ("funnel", 14 / 16, P),
        ("ripple2", 13 / 16, P),
        ("volcano", 14 / 16, P),
        ("alt2",   12 / 16, P),
        ("donut",  14 / 16, P),
        ("finale",  0.0, P),
    ]


if PROFILE == "drop":
    # opens with every ball high up; rings are released centre-first, fall, and bounce into the beat
    PRE = 0.0
    DROP_H = 4.2
    SCHEDULE = [
        ("drop",     0.00, P),
        ("wave2",    0.30, P),
        ("terraces", 0.42, P),
        ("bell",     0.52, P),
        ("twinring", 0.60, P),
        ("invbell",  0.66, P),
        ("crown",    0.72, P),
        ("wave2",    0.80, P),
        ("terraces", 0.84, P),
        ("bell",     0.86, P),
        ("twinring", 0.84, P),
        ("alt",      0.70, P),
        ("ripple2",  0.86, P),
        ("crown",    0.86, P),
        ("invbell",  0.86, P),
        ("finale",   0.00, 2.05),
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
    """Every pattern depends only on distance from the centre, so shapes stay perfectly
    round/symmetric at all times (including the rebound hops, which use the same f)."""
    u = U
    if name in ("sync", "finale", "drop"):
        return np.zeros(N)
    if name == "dome":
        return u
    if name == "funnel":
        return 1 - u
    if name == "ripple":
        return 0.5 - 0.5 * np.cos(3 * np.pi * u)
    if name == "ripple2":
        return 0.5 - 0.5 * np.cos(5 * np.pi * u)
    if name == "donut":       # one ring-shaped wave crest at mid radius
        return 1 - np.exp(-((u - 0.55) ** 2) / (2 * 0.17 ** 2))
    if name == "volcano":     # dome with a crater in the middle
        return np.abs(u - 0.3) / 0.7
    if name == "alt":         # every other ring high / low
        return (RING % 2).astype(float)
    if name == "alt2":        # pairs of rings high / low
        return ((RING // 2) % 2).astype(float)
    if name == "bell":        # centre lands first -> bell rising in the middle on the rebound
        return np.exp(-u ** 2 / 0.12)
    if name == "invbell":
        return 1 - np.exp(-u ** 2 / 0.12)
    if name == "terraces":    # stepped ziggurat
        return np.floor(u * 3.999) / 3
    if name == "wave2":
        return 0.5 - 0.5 * np.cos(4 * np.pi * u)
    if name == "twinring":    # two ring-shaped crests
        return 1 - np.maximum(np.exp(-((u - 0.33) ** 2) / 0.008), np.exp(-((u - 0.78) ** 2) / 0.008))
    if name == "crown":
        return 0.5 + 0.5 * u * np.cos(6 * np.pi * u)
    raise ValueError(name)


def build():
    cyc = []
    t = PRE
    for i, (name, s, tmax) in enumerate(SCHEDULE):
        f = pattern(name)
        if SONG is not None:
            f = np.round(s * f * 16) / 16 / max(s, 1e-9) if s > 0 else f  # quantise to 16th notes
        T = tmax * (1 - s * f)
        span = f.max() - f.min()
        q = (f - f.min()) / span if span > 1e-6 else U.copy()
        if span > 1e-6 and len(np.unique(np.round(f, 4))) < 6:
            q = 0.7 * q + 0.3 * (1 - U)   # few landing groups: spread each group into a chord
        # earliest lander (highest f) -> lowest note; for sync: by radius
        note = np.round((1 - q) * (Q - 1)).astype(int) if span > 1e-6 else np.round(q * (Q - 1)).astype(int)
        if name == "drop":
            rel = 0.045 * RING                                  # centre released first
            tfall = np.sqrt(2 * DROP_H / G)
            land = rel + tfall
            period = float(land.max()) + 0.30                  # outer ring still rebounds a little
            cyc.append(dict(name=name, t0=t, T=land, tmax=period, period=period, hops=None, rel=rel,
                            note=np.round(U * (Q - 1)).astype(int), chord=i % 4))
            t += period
            continue
        if name == "finale":
            hops = [tmax * E ** k for k in range(1, 7 if SONG is None else 6)]
            period = tmax + sum(hops)
        else:
            hops = None
            period = tmax
        cyc.append(dict(name=name, t0=t, T=T, tmax=tmax, period=period, hops=hops, note=note, chord=i % 4))
        t += period
    end = cyc[-1]["t0"] + cyc[-1]["period"] + TAIL
    if SONG is not None:
        end = SONG["t_end"] - SONG["t_start"]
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
    if c["name"] == "drop":
        rel = c["rel"]
        fall = tau - rel
        h = np.where(fall < 0, DROP_H, DROP_H - 0.5 * G * np.maximum(fall, 0) ** 2)
        reb = tau >= T
        th = c["period"] - T[reb]; t2 = tau - T[reb]
        h[reb] = 0.5 * G * t2 * (th - t2)
        return np.maximum(h, 0), ci
    a = tau < T
    h[a] = v[a] * tau - 0.5 * G * tau ** 2
    if c["hops"] is None:
        # rebound hop filling the rest of the period: lands exactly on the next launch
        b = (~a) & (tau < c["period"])
        th = c["period"] - T[b]
        t2 = tau - T[b]
        h[b] = 0.5 * G * t2 * (th - t2)
    else:
        start = c["tmax"]
        for d in c["hops"]:
            if start <= tau < start + d:
                t2 = tau - start
                h[:] = 0.5 * G * t2 * (d - t2)
            start += d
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
        if c["name"] == "drop":
            out[-1] = (c["t0"] + c["T"], np.arange(N), notes, np.ones(N))
            out.append((np.full(N, c["t0"] + c["period"]), np.arange(N), notes, np.full(N, 0.45)))
            continue
        if c["hops"] is None:
            sel = (c["tmax"] - c["T"]) > 0.02  # rebounders land again on the beat
            out.append((np.full(sel.sum(), c["t0"] + c["tmax"]), np.where(sel)[0], notes[sel], np.full(sel.sum(), 0.45)))
        else:
            start = c["t0"] + c["tmax"]
            for k, d in enumerate(c["hops"]):
                start += d
                out.append((np.full(N, start), np.arange(N), notes, np.full(N, 0.6 * E ** (k + 1))))
    t = np.concatenate([o[0] for o in out]); idx = np.concatenate([o[1] for o in out])
    nt = np.concatenate([o[2] for o in out]); w = np.concatenate([o[3] for o in out])
    return t, idx, nt, w


if __name__ == "__main__":
    print("balls", N, "duration", round(DURATION, 2), "frames", NFRAMES)
    for c in CYCLES:
        print(f'{c["name"]:8s} t0={c["t0"]:.2f} Tmin={c["T"].min():.2f} period={c["period"]:.2f}')


if PROFILE == "elise":
    import elise as _el
    heights = _el.heights
    plate_offset = _el.plate_offset
    DURATION = _el.DURATION
    NFRAMES = _el.NFRAMES


if PROFILE == "grow":
    import grow as _gr
    X, Z, RING, N, R = _gr.X, _gr.Z, _gr.RING, _gr.N, _gr.R
    K = _gr.K_END
    CYCLES, DURATION, NFRAMES, T0S = _gr.CYCLES, _gr.DURATION, _gr.NFRAMES, _gr.T0S
    heights = _gr.heights
    plate_offset = _gr.plate_offset
    landing_events = _gr.landing_events


if PROFILE == "snake":
    import snake as _sn
    X, Z, RING, N, R = _sn.X, _sn.Z, _sn.RING, _sn.N, _sn.R
    K = _sn.K_END
    CYCLES, DURATION, NFRAMES, T0S = _sn.CYCLES, _sn.DURATION, _sn.NFRAMES, _sn.T0S
    heights = _sn.heights
    plate_offset = _sn.plate_offset
    landing_events = _sn.landing_events


if PROFILE == "sqgrid":
    import sqgrid as _sg
    X, Z, RING, N, R = _sg.X, _sg.Z, _sg.RING, _sg.N, _sg.R
    K = _sg.K_END
    CYCLES, DURATION, NFRAMES, T0S = _sg.CYCLES, _sg.DURATION, _sg.NFRAMES, _sg.T0S
    heights = _sg.heights
    plate_offset = _sg.plate_offset
    landing_events = _sg.landing_events
