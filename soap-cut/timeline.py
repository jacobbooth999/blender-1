"""Soap-cutting short: three bars cut into 10, 50 and 100 pieces.

Everything is a deterministic function of time: which cuts are done, where the knife is,
how far pieces have slid apart, and the list of sound events.
"""
import math
import numpy as np

FPS = 30
L, W, H = 1.0, 0.5, 0.25          # bar size (x, z, y)
GAP = 0.014                        # slide apart after each vertical cut
APPROACH, LIFT = 0.30, 0.26       # knife travel fractions are scaled per cut


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


def grid(n, lo, hi):
    return [lo + (hi - lo) * i / n for i in range(1, n)]


SEGMENTS = [
    dict(n=10, soap=(0.74, 0.62, 0.93), bg=(0.89, 0.85, 0.97),
         cuts=[("z", 0.0)] + [("x", c) for c in grid(5, -0.5, 0.5)], dur=0.95),
    dict(n=50, soap=(0.56, 0.88, 0.74), bg=(0.84, 0.95, 0.90),
         cuts=[("x", c) for c in grid(10, -0.5, 0.5)] + [("z", c) for c in grid(5, -0.25, 0.25)], dur=0.62),
    dict(n=100, soap=(1.00, 0.70, 0.62), bg=(0.99, 0.89, 0.85),
         cuts=[("y", H / 2)] + [("x", c) for c in grid(10, -0.5, 0.5)] + [("z", c) for c in grid(5, -0.25, 0.25)], dur=0.52),
]
INTRO, HOLD, TRANS, FINALE, OUTRO = 1.1, 0.9, 1.3, 2.4, 2.2


def build():
    t = INTRO
    for si, s in enumerate(SEGMENTS):
        cuts = []
        for ci, (ax, c) in enumerate(s["cuts"]):
            d = s["dur"] * (2.0 if ax == "y" else 1.0)
            # contact = blade touches soap, bottom = through to the board
            cuts.append(dict(ax=ax, c=c, t0=t, contact=t + d * 0.28, bottom=t + d * 0.72, t1=t + d))
            t += d
        s["cuts_t"] = cuts
        s["end"] = t
        if si < len(SEGMENTS) - 1:
            s["exit"] = t + HOLD; t = s["exit"] + TRANS
            SEGMENTS[si + 1]["start"] = s["exit"]
        else:
            s["finale"] = t + 0.35; t = s["finale"] + FINALE + OUTRO
    SEGMENTS[0]["start"] = 0.0
    return t


DURATION = build()
NFRAMES = int(round(DURATION * FPS))


def seg_at(t):
    for si in range(len(SEGMENTS) - 1, -1, -1):
        if t >= SEGMENTS[si]["start"] or si == 0:
            return si
    return 0


def bar_offset(si, t):
    """x offset of segment si's bar (slides in from right, out to left)."""
    s = SEGMENTS[si]
    off = 0.0
    if si > 0:
        a = SEGMENTS[si - 1]["exit"]
        off += 1.75 * (1 - ease((t - a) / TRANS))
    if "exit" in s:
        off -= 1.75 * ease((t - s["exit"]) / TRANS)
    return off


def pieces(si, t):
    """Boxes for segment si at time t: lo (n,3), hi (n,3), ext flags (n,6) [x-,x+,y-,y+,z-,z+]."""
    s = SEGMENTS[si]
    done = [c for c in s["cuts_t"] if t >= c["bottom"]]
    cx = sorted([c["c"] for c in done if c["ax"] == "x"])
    cy = sorted([c["c"] for c in done if c["ax"] == "y"])
    cz = sorted([c["c"] for c in done if c["ax"] == "z"])
    xs = [-L / 2] + cx + [L / 2]; ys = [0.0] + cy + [H]; zs = [-W / 2] + cz + [W / 2]
    lo, hi, ext, idx = [], [], [], []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            for k in range(len(zs) - 1):
                lo.append([xs[i], ys[j], zs[k]]); hi.append([xs[i + 1], ys[j + 1], zs[k + 1]])
                ext.append([i == 0, i == len(xs) - 2, j == 0, j == len(ys) - 2, k == 0, k == len(zs) - 2])
    lo = np.array(lo); hi = np.array(hi); ext = np.array(ext)
    ctr = (lo + hi) / 2
    disp = np.zeros_like(lo)
    for c in done:
        if c["ax"] == "y":
            continue
        a = 0 if c["ax"] == "x" else 2
        e = ease_out((t - c["bottom"]) / 0.22)
        disp[:, a] += np.sign(ctr[:, a] - c["c"]) * GAP / 2 * e
    if "finale" in s:  # ripple spread of the 100 cubes
        r = np.sqrt((ctr[:, 0] / L) ** 2 + (ctr[:, 2] / W) ** 2)
        tt = t - s["finale"] - r * 0.9
        e = np.array([ease_out(v / 0.35) for v in tt])
        disp[:, 0] += ctr[:, 0] / (L / 2) * 0.10 * e
        disp[:, 2] += ctr[:, 2] / (W / 2) * 0.05 * e
    off = bar_offset(si, t)
    disp[:, 0] += off
    return lo + disp, hi + disp, ext


def knife(si, t):
    """Knife boxes (blade, handle) or None. Returns (lo, hi, axis)."""
    s = SEGMENTS[si]
    cuts = s["cuts_t"]
    off = bar_offset(si, t)
    if t < cuts[0]["t0"] - 0.45 or t > cuts[-1]["t1"] + 0.45:
        return None
    # find active or nearest cut
    ci = 0
    for i, c in enumerate(cuts):
        if t >= c["t0"]: ci = i
    c = cuts[ci]
    ax = c["ax"]
    pos = c["c"]
    high = H + 0.42
    if t < c["t0"]:                       # entering before first cut: descend from far above
        lift = high + 2.0 * (1 - ease((t - (c["t0"] - 0.45)) / 0.45))
    elif t < c["contact"]:
        lift = high - (high - H) * ease((t - c["t0"]) / (c["contact"] - c["t0"]))
    elif t < c["bottom"]:
        x = (t - c["contact"]) / (c["bottom"] - c["contact"])
        lift = H * (1 - (0.65 * x + 0.35 * x * x))
    else:
        x = (t - c["bottom"]) / (c["t1"] - c["bottom"])
        lift = high * ease(x)
        if ci == len(cuts) - 1:
            lift = high + 2.0 * ease(x * 0.8)
        elif cuts[ci + 1]["ax"] == ax:   # slide over to the next cut position while lifting
            pos = c["c"] + (cuts[ci + 1]["c"] - c["c"]) * ease((x - 0.3) / 0.7)
        else:                             # changing direction: go up high, swap while out of frame
            lift = high + 2.0 * ease(x)
    if t > cuts[-1]["t1"]:
        lift = high + 2.0
    th, bh, bl = 0.007, 0.34, 1.05        # blade thickness, height, length
    if ax == "x":    # blade plane x=pos, long along z, handle at -z (far side)
        lo = [pos - th / 2 + off, lift, -bl / 2 + 0.14]; hi = [pos + th / 2 + off, lift + bh, bl / 2 + 0.14]
        hlo = [pos - 0.016 + off, lift + 0.08, -bl / 2 + 0.14 - 0.42]; hhi = [pos + 0.016 + off, lift + 0.22, -bl / 2 + 0.14]
    elif ax == "z":  # blade plane z=pos, long along x, handle at +x
        lo = [-bl / 2 - 0.1 + off, lift, pos - th / 2]; hi = [bl / 2 - 0.1 + off, lift + bh, pos + th / 2]
        hlo = [bl / 2 - 0.1 + off, lift + 0.08, pos - 0.016]; hhi = [bl / 2 + 0.32 + off, lift + 0.22, pos + 0.016]
    else:            # horizontal slice at y=pos, blade flat, slides from front (+z) to back
        if t < c["contact"]:
            zf = 0.9 - (0.9 - (W / 2)) * ease((t - c["t0"]) / (c["contact"] - c["t0"]))
        elif t < c["bottom"]:
            zf = W / 2 - W * (t - c["contact"]) / (c["bottom"] - c["contact"])
        else:
            zf = -W / 2 - 1.5 * ease((t - c["bottom"]) / (c["t1"] - c["bottom"]))
        if t < cuts[0]["t0"]:
            zf = 0.9 + 2.0 * (1 - ease((t - (cuts[0]["t0"] - 0.45)) / 0.45))
        # zf = leading (cutting) edge position; blade extends toward +z
        lo = [-bl / 2 - 0.1 + off, pos - th / 2, zf]; hi = [bl / 2 - 0.1 + off, pos + th / 2, zf + bh]
        hlo = [bl / 2 - 0.1 + off, pos - 0.016, zf + 0.06]; hhi = [bl / 2 + 0.32 + off, pos + 0.016, zf + 0.2]
        ax = "y"
    return np.array([lo, hlo]), np.array([hi, hhi]), ax


def sound_events():
    ev = []
    for si, s in enumerate(SEGMENTS):
        for c in s["cuts_t"]:
            ev.append(dict(kind="cut", t=c["contact"], t_end=c["bottom"], ax=c["ax"], x=c["c"] if c["ax"] == "x" else 0.0,
                           size=s["n"], approach=c["t0"]))
            if c["ax"] != "y":
                ev.append(dict(kind="sep", t=c["bottom"] + 0.03, size=s["n"]))
        if "exit" in s:
            ev.append(dict(kind="whoosh", t=s["exit"], dur=TRANS))
        if "finale" in s:
            lo, hi, _ = pieces(si, s["finale"])
            ctr = (lo + hi) / 2
            r = np.sqrt((ctr[:, 0] / L) ** 2 + (ctr[:, 2] / W) ** 2)
            for ri in np.unique(np.round(r * 0.9 / 0.04)):
                ev.append(dict(kind="tick", t=s["finale"] + ri * 0.04 + 0.05, n=int((np.round(r * 0.9 / 0.04) == ri).sum())))
    return ev


if __name__ == "__main__":
    print("duration", round(DURATION, 2), "frames", NFRAMES)
    for s in SEGMENTS:
        print(s["n"], "start", round(s["start"], 2), "cuts", len(s["cuts_t"]), "end", round(s["end"], 2), "pieces", len(pieces(SEGMENTS.index(s), s["end"] + 0.5)[0]))
