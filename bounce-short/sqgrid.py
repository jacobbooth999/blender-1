"""Square grid profile (choreographed): 18x18 balls on the square plate. Opens with the
grid falling from above (released centre-out in square rings), then a hypnotic sequence of
symmetric square patterns with growing spread, ending in a big synced bounce."""
import math
import numpy as np
import choreo as C
import square as SQ

NG = 48                                   # dense grid like the reference video
SP = 2.9 / (NG - 1)                       # same footprint as before, balls nearly touching
BR = 0.47 * SP
KS = NG / 18                              # pattern scale vs the old 18x18 grid
g = (np.arange(NG) - (NG - 1) / 2)
GU, GV = np.meshgrid(g, g)
GU = GU.ravel(); GV = GV.ravel()
X = GU * SP; Z = GV * SP
N = len(X)
R = (NG - 1) / 2 * SP
HALF = (NG - 1) / 2
CHEB = np.maximum(np.abs(GU), np.abs(GV)) / HALF          # square rings
MANH = (np.abs(GU) + np.abs(GV)) / (2 * HALF)            # diamonds
RING = np.round(CHEB * HALF).astype(int)
P = 1.25
APEX = 1.3
G = 8 * APEX / P ** 2
DROP_H = 1.9
K_END = NG


def pattern(name):
    if name in ("drop", "finale"): return np.zeros(N)
    if name == "pyramid": return CHEB                          # edges land first -> pyramid
    if name == "pit": return 1 - CHEB
    if name == "diamond": return MANH
    if name == "checker":
        b = max(1, int(round(KS)))
        return ((np.floor((GU + HALF) / b) + np.floor((GV + HALF) / b)) % 2).astype(float)
    if name == "blocks":
        b = max(2, int(round(2 * KS)))
        return ((np.floor((GU + HALF) / b) + np.floor((GV + HALF) / b)) % 2).astype(float)
    if name == "sqripple": return 0.5 - 0.5 * np.cos(3 * np.pi * CHEB)
    if name == "diaripple": return 0.5 - 0.5 * np.cos(3 * np.pi * MANH)
    if name == "xcross": return np.minimum(np.abs(GU - GV), np.abs(GU + GV)) / (2 * HALF)
    if name == "plus": return np.minimum(np.abs(GU), np.abs(GV)) / HALF
    raise ValueError(name)


SCHEDULE = [("drop", 0.0), ("pyramid", 0.30), ("pit", 0.40), ("checker", 0.50), ("diamond", 0.55),
            ("sqripple", 0.62), ("xcross", 0.66), ("plus", 0.70), ("diaripple", 0.75), ("blocks", 0.70),
            ("pyramid", 0.85), ("xcross", 0.85), ("sqripple", 0.86), ("diamond", 0.86), ("plus", 0.86),
            ("checker", 0.80), ("finale", 0.0)]


def build():
    t = 0.0
    cyc = []
    for i, (name, s) in enumerate(SCHEDULE):
        f = pattern(name)
        if name == "drop":
            rel = 0.05 * RING / KS
            land = rel + math.sqrt(2 * DROP_H / G)
            period = float(land.max()) + 0.30
            cyc.append(dict(name=name, t0=t, T=land, tmax=period, period=period, hops=None, rel=rel,
                            note=np.round(CHEB * (C.Q - 1)).astype(int), chord=i % 4))
            t += period; continue
        if name == "finale":
            tf = 1.15 * P
            hops = [tf * 0.5 ** k for k in range(1, 6)]
            cyc.append(dict(name=name, t0=t, T=np.full(N, tf), tmax=tf, period=tf + sum(hops), hops=hops,
                            note=np.round(CHEB * (C.Q - 1)).astype(int), chord=i % 4))
            t += tf + sum(hops); continue
        T = P * (1 - s * f)
        span = f.max() - f.min()
        q = (f - f.min()) / span
        if len(np.unique(np.round(f, 4))) < 6:
            q = 0.7 * q + 0.3 * (1 - CHEB)
        note = np.clip(np.round((1 - q) * (C.Q - 1)), 0, C.Q - 1).astype(int)
        cyc.append(dict(name=name, t0=t, T=T, tmax=P, period=P, hops=None, note=note, chord=i % 4))
        t += P
    return cyc, t + 1.0


CYCLES, DURATION = build()
T0S = np.array([c["t0"] for c in CYCLES])
NFRAMES = int(round(DURATION * C.FPS))


def heights(t):
    ci = int(np.searchsorted(T0S, t, side="right") - 1)
    c = CYCLES[max(ci, 0)]
    tau = t - c["t0"]; T = c["T"]
    h = np.zeros(N)
    if c["name"] == "drop":
        fall = tau - c["rel"]
        h = np.where(fall < 0, DROP_H, DROP_H - 0.5 * G * np.maximum(fall, 0) ** 2)
        reb = tau >= T
        th = c["period"] - T[reb]; t2 = tau - T[reb]
        h[reb] = 0.5 * G * t2 * (th - t2)
        return np.maximum(h, 0), ci
    if c["hops"] is None:
        a = tau < T
        h[a] = 0.5 * G * tau * (T[a] - tau)
        b = (~a) & (tau < c["period"])
        th = c["period"] - T[b]; t2 = tau - T[b]
        h[b] = 0.5 * G * t2 * (th - t2)
    else:
        tf = c["tmax"]
        if tau < tf:
            h[:] = 0.5 * G * tau * (tf - tau)
        else:
            s0 = tf
            for d in c["hops"]:
                if s0 <= tau < s0 + d:
                    x = tau - s0; h[:] = 0.5 * G * x * (d - x)
                s0 += d
    return np.maximum(h, 0), ci


def plate_offset(t):
    y = 0.0
    for c in CYCLES:
        if c["name"] == "drop": continue
        tau = t - c["t0"]
        amp = 0.05 if c["name"] != "finale" else 0.10
        if -0.09 < tau < 0:
            x = (tau + 0.09) / 0.09; y -= amp * x * x * (3 - 2 * x)
        elif 0 <= tau < 0.6:
            y += amp * np.exp(-tau * 14) * np.cos(tau * 45)
    return y


def landing_events():
    out = []
    for c in CYCLES:
        notes = np.array(C.chord_notes(c["chord"]))[c["note"]]
        out.append((c["t0"] + c["T"], np.arange(N), notes, np.ones(N)))
        if c["hops"] is None:
            sel = (c["period"] - c["T"]) > 0.02
            out.append((np.full(sel.sum(), c["t0"] + c["period"]), np.where(sel)[0], notes[sel], np.full(sel.sum(), 0.45)))
        else:
            s0 = c["t0"] + c["tmax"]
            for k, d in enumerate(c["hops"]):
                s0 += d
                out.append((np.full(N, s0), np.arange(N), notes, np.full(N, 0.6 * 0.5 ** (k + 1))))
    t = np.concatenate([o[0] for o in out]); idx = np.concatenate([o[1] for o in out])
    nt = np.concatenate([o[2] for o in out]); w = np.concatenate([o[3] for o in out])
    return t, idx, nt, w
