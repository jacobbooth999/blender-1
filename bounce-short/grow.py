"""'Growing hive' profile: hexagonal plate + hexagonal ball rings.

Starts with K_START rings; after every full synced hit a new ring drops in from above and
joins, the plate grows to fit and the camera pulls back. Every ring has its own colour,
stepping through the rainbow. Shapes are radial in hex-distance, so always symmetric.
"""
import math
import numpy as np
import choreo as C

D = C.D
K_START, K_END = 3, 24
P = 1.4
SQ3 = math.sqrt(3)


def hexlayout(K):
    xs, zs, rings = [], [], []
    for q in range(-K + 1, K):
        for r in range(-K + 1, K):
            k = max(abs(q), abs(r), abs(q + r))
            if k < K:
                xs.append(D * (q + r / 2)); zs.append(D * r * SQ3 / 2); rings.append(k)
    return np.array(xs), np.array(zs), np.array(rings)


X, Z, RING = hexlayout(K_END)
N = len(X)
R = (K_END - 1) * D

NAMES = ["sync", "dome", "funnel", "dome", "funnel", "ripple", "steps", "funnel", "donut", "dome",
         "alt", "ripple", "volcano", "steps", "funnel", "wave", "dome", "alt2", "donut", "ripple2",
         "volcano", "dome", "funnel"]


def apex_for(k):          # apex height for a formation of k rings
    return 1.1 * ((k - 1 + 0.75) * D) + 0.25


def pattern(name, u, ring):
    if name in ("sync", "finale"): return np.zeros_like(u)
    if name == "dome": return u
    if name == "funnel": return 1 - u
    if name == "ripple": return 0.5 - 0.5 * np.cos(3 * np.pi * u)
    if name == "ripple2": return 0.5 - 0.5 * np.cos(5 * np.pi * u)
    if name == "wave": return 0.5 - 0.5 * np.cos(2 * np.pi * u)
    if name == "donut": return 1 - np.exp(-((u - 0.55) ** 2) / (2 * 0.17 ** 2))
    if name == "volcano": return np.abs(u - 0.3) / 0.7
    if name == "steps": return np.floor(u * 3.999) / 3        # ziggurat terraces
    if name == "alt": return (ring % 2).astype(float)
    if name == "alt2": return ((ring // 2) % 2).astype(float)
    raise ValueError(name)


def build():
    cyc = []
    t = C.PRE
    for i, name in enumerate(NAMES):
        kc = min(K_START + i, K_END)
        act = RING < kc
        u = RING / max(kc - 1, 1)
        s = min(0.85, 0.12 + 0.065 * i) if name != "sync" else 0.0
        f = np.where(act, pattern(name, u, RING), 0.0)
        T = P * (1 - s * f)
        span = f[act].max() - f[act].min()
        q = (f - f[act].min()) / span if span > 1e-6 else u
        if span > 1e-6 and len(np.unique(np.round(f[act], 4))) < 6:
            q = 0.7 * q + 0.3 * (1 - u)
        note = np.clip(np.round((1 - q) * (C.Q - 1)), 0, C.Q - 1).astype(int) if span > 1e-6 else np.clip(np.round(q * (C.Q - 1)), 0, C.Q - 1).astype(int)
        ap = apex_for(kc)
        cyc.append(dict(name=name, t0=t, T=T, tmax=P, period=P, hops=None, note=note, chord=i % 4,
                        kc=kc, new=kc if kc < K_END else -1, G=8 * ap / P ** 2, apex=ap))
        t += P
    ap = apex_for(K_END) * 1.45
    tf = P * 1.2
    hops = [tf * 0.5 ** k for k in range(1, 6)]
    cyc.append(dict(name="finale", t0=t, T=np.full(N, tf), tmax=tf, period=tf + sum(hops), hops=hops,
                    note=np.clip(np.round(RING / (K_END - 1) * (C.Q - 1)), 0, C.Q - 1).astype(int),
                    chord=len(NAMES) % 4, kc=K_END, new=-1, G=8 * ap / tf ** 2, apex=ap))
    end = t + cyc[-1]["period"] + 0.9
    return cyc, end


CYCLES, DURATION = build()
T0S = np.array([c["t0"] for c in CYCLES])
NFRAMES = int(round(DURATION * C.FPS))
SPAWN_H = 1.0  # new ring falls from apex*... (scaled per cycle)


def _cycle(t):
    return int(np.searchsorted(T0S, t, side="right") - 1)


def state(t):
    """heights above rest, visibility scale per ball, cycle index."""
    ci = _cycle(t)
    if ci < 0:
        return np.zeros(N), (RING < K_START).astype(float), -1
    c = CYCLES[ci]
    G, T, tau = c["G"], c["T"], t - c["t0"]
    h = np.zeros(N)
    vis = (RING < c["kc"]).astype(float)
    act = RING < c["kc"]
    if c["hops"] is None:
        a = act & (tau < T)
        v = G * T / 2
        h[a] = v[a] * tau - 0.5 * G * tau ** 2
        b = act & (~a) & (tau < P)
        th = P - T[b]; t2 = tau - T[b]
        h[b] = 0.5 * G * t2 * (th - t2)
        # new ring falls in and lands with everyone on the closing hit
        if c["new"] >= 0:
            nr = RING == c["new"]
            hs = c["apex"] * 2.2
            Gf = 2.5 * G                     # snappier drop for the newcomer
            tfall = math.sqrt(2 * hs / Gf)
            ts = P - tfall
            if tau >= ts:
                h[nr] = 0.5 * Gf * (P - tau) ** 2
                vis[nr] = min(1.0, (tau - ts) / 0.12)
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
    return np.maximum(h, 0), vis, ci


def heights(t):
    h, _, ci = state(t)
    return h, ci


def ring_count(t):
    """smooth ring count for camera / plate size (grows while the new ring falls)."""
    ci = _cycle(t)
    if ci < 0: return float(K_START)
    c = CYCLES[ci]
    if c["new"] < 0: return float(c["kc"])
    x = min(1.0, max(0.0, (t - c["t0"]) / P))
    x = x * x * (3 - 2 * x)
    return c["kc"] + x


def plate_offset(t):
    y = 0.0
    for c in CYCLES:
        tau = t - c["t0"]
        amp = 0.04 if c["name"] != "finale" else 0.09
        if -0.09 < tau < 0:
            x = (tau + 0.09) / 0.09; y -= amp * x * x * (3 - 2 * x)
        elif 0 <= tau < 0.6:
            y += amp * np.exp(-tau * 14) * np.cos(tau * 45)
    return y


def landing_events():
    out = []
    for c in CYCLES:
        notes = np.array(C.chord_notes(c["chord"]))[c["note"]]
        act = np.where(RING < c["kc"])[0]
        out.append((c["t0"] + c["T"][act], act, notes[act], np.ones(len(act))))
        if c["hops"] is None:
            sel = act[(P - c["T"][act]) > 0.02]
            out.append((np.full(len(sel), c["t0"] + P), sel, notes[sel], np.full(len(sel), 0.45)))
            if c["new"] >= 0:
                nr = np.where(RING == c["new"])[0]
                top = np.array(C.chord_notes((c["chord"] + 1) % 4))[-1]
                out.append((np.full(len(nr), c["t0"] + P), nr, np.full(len(nr), top), np.full(len(nr), 1.2)))
        else:
            s0 = c["t0"] + c["tmax"]
            for k, d in enumerate(c["hops"]):
                s0 += d
                out.append((np.full(N, s0), np.arange(N), notes, np.full(N, 0.6 * 0.5 ** (k + 1))))
    t = np.concatenate([o[0] for o in out]); idx = np.concatenate([o[1] for o in out])
    nt = np.concatenate([o[2] for o in out]); w = np.concatenate([o[3] for o in out])
    return t, idx, nt, w


def colors(h, apex):
    k = RING.astype(float)
    hue = (0.80 - 0.045 * k) % 1.0
    sat = 0.85 - 0.35 * np.clip(h / apex, 0, 1)
    val = 0.62 + 0.55 * np.clip(h / apex, 0, 1)
    i = np.floor(hue * 6).astype(int) % 6
    f = hue * 6 - np.floor(hue * 6)
    p_ = val * (1 - sat); q_ = val * (1 - f * sat); t_ = val * (1 - (1 - f) * sat)
    rgb = np.select([i[:, None] == j for j in range(6)],
                    [np.stack(v, 1) for v in ((val, t_, p_), (q_, val, p_), (p_, val, t_), (p_, q_, val), (t_, p_, val), (val, p_, q_))])
    return rgb
