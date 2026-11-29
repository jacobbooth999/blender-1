"""Snake profile: hexagonal plate, balls ordered along a hexagonal spiral. Each ball lands a
little after the previous one in the spiral, so landings snake around the hexagon.
The delay (spread) grows, holds, tightens, reverses, and ends in one big synced bounce."""
import math
import numpy as np
import choreo as C
import grow as GW

D = C.D
K_END = 9
K_START = K_END
X, Z, RING = GW.hexlayout(K_END)
N = len(X)
R = (K_END - 1) * D
P = 1.35

# spiral order: ring by ring, walking around each hexagon (angle), seam rotating per ring
ang = (np.arctan2(Z, X) + 2 * np.pi) % (2 * np.pi)
seam = RING * 0.35
key = RING * 10.0 + ((ang - seam) % (2 * np.pi)) / (2 * np.pi)
ORDER = np.empty(N, int); ORDER[np.argsort(key)] = np.arange(N)
Q = ORDER / (N - 1)                                  # 0 = snake head (centre) ... 1 = tail

# (spread, direction) per cycle: spread = fraction of the beat the snake is stretched over
SPREADS = ([(s, +1) for s in (0.0, 0.08, 0.16, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.85, 0.85)]
           + [(s, +1) for s in (0.65, 0.45, 0.25, 0.0)]
           + [(s, -1) for s in (0.2, 0.4, 0.6, 0.8, 0.8)]
           + [(s, -1) for s in (0.55, 0.3, 0.0)])


def apex_for(k):
    return GW.apex_for(k)


APEX = apex_for(K_END)
G = 8 * APEX / P ** 2


def build():
    t0 = C.PRE
    land = [np.full(N, t0)]          # launch from rest
    cyc = []
    for ci, (s, dr) in enumerate(SPREADS):
        q = Q if dr > 0 else 1 - Q
        T = t0 + P
        land.append(T + s * P * q)
        frac = q if s > 0 else Q
        note = np.clip(np.round(frac * (C.Q - 1)), 0, C.Q - 1).astype(int)
        cyc.append(dict(name="snake", t0=t0, tmax=P, period=P, hops=None, chord=ci % 4, kc=K_END, new=-1,
                        apex=APEX, note=note, land=land[-1].copy(), T=np.full(N, P)))
        t0 = T
    # finale: a big synced launch, then halving hops (all land together)
    tf = 1.25 * P
    fin_land = t0 + tf
    land.append(np.full(N, fin_land))
    hops = [tf * 0.5 ** k for k in range(1, 6)]
    s0 = fin_land
    for d in hops:
        s0 += d; land.append(np.full(N, s0))
    cyc.append(dict(name="finale", t0=t0, tmax=tf, period=tf + sum(hops), hops=hops, chord=len(SPREADS) % 4,
                    kc=K_END, new=-1, apex=APEX * 1.5625, note=np.clip(np.round(Q * (C.Q - 1)), 0, C.Q - 1).astype(int),
                    land=np.full(N, fin_land), T=np.full(N, tf)))
    return cyc, np.stack(land, 1), s0 + 1.0


CYCLES, LAND, DURATION = build()
T0S = np.array([c["t0"] for c in CYCLES])
NFRAMES = int(round(DURATION * C.FPS))


def state(t):
    k = (LAND <= t).sum(axis=1) - 1          # index of last landing per ball
    h = np.zeros(N)
    ok = (k >= 0) & (k < LAND.shape[1] - 1)
    a = LAND[np.arange(N)[ok], k[ok]]; b = LAND[np.arange(N)[ok], k[ok] + 1]
    x = t - a; Gd = b - a
    h[ok] = 0.5 * G * x * (Gd - x)
    ci = int(np.searchsorted(T0S, t, side="right") - 1)
    return np.maximum(h, 0), np.ones(N), ci


def heights(t):
    h, _, ci = state(t)
    return h, ci


def ring_count(t):
    return float(K_END)


def plate_offset(t):
    y = 0.0
    for tt, amp in ((C.PRE, 0.04), (CYCLES[-1]["t0"], 0.09)):
        tau = t - tt
        if -0.09 < tau < 0:
            x = (tau + 0.09) / 0.09; y -= amp * x * x * (3 - 2 * x)
        elif 0 <= tau < 0.6:
            y += amp * np.exp(-tau * 14) * np.cos(tau * 45)
    return y


def landing_events():
    out = []
    for ci, c in enumerate(CYCLES):
        notes = np.array(C.chord_notes(c["chord"]))[c["note"]]
        w = np.ones(N) * (1.6 if c["name"] == "finale" else 1.0)
        out.append((c["land"], np.arange(N), notes, w))
        if c["hops"]:
            s0 = c["land"][0]
            for kk, d in enumerate(c["hops"]):
                s0 += d
                out.append((np.full(N, s0), np.arange(N), notes, np.full(N, 0.6 * 0.5 ** (kk + 1))))
    t = np.concatenate([o[0] for o in out]); idx = np.concatenate([o[1] for o in out])
    nt = np.concatenate([o[2] for o in out]); w = np.concatenate([o[3] for o in out])
    return t, idx, nt, w


def colors(h, apex):
    hue = (0.82 - 0.95 * Q) % 1.0
    sat = 0.85 - 0.35 * np.clip(h / apex, 0, 1)
    val = 0.62 + 0.55 * np.clip(h / apex, 0, 1)
    i = np.floor(hue * 6).astype(int) % 6
    f = hue * 6 - np.floor(hue * 6)
    p_ = val * (1 - sat); q_ = val * (1 - f * sat); t_ = val * (1 - (1 - f) * sat)
    return np.select([i[:, None] == j for j in range(6)],
                     [np.stack(v, 1) for v in ((val, t_, p_), (q_, val, p_), (p_, val, t_), (p_, q_, val), (t_, p_, val), (val, p_, q_))])
