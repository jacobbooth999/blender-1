"""Soap chopping short: three bars get 10, 50 and 100 chops. Every chop slices a piece off
the end; the slice tips over and falls onto the row of fallen slices, which gets nudged along.
Everything is a deterministic function of time.
"""
import math
import numpy as np

FPS = 30
L, W, H = 1.0, 0.42, 0.22         # classic soap bar (x length, z width, y height)
ROUND = 0.075                      # edge rounding radius (pillow-shaped bar)
SHELL = 0.022                      # thickness of the outer colour layer
KEEP = 0.10                        # stub left over at the end
LEAN_GAP = 0.09                    # chain spacing = slice thickness + LEAN_GAP
SEG_DX = -4.0                      # each new bar sits further left; the camera pans to it


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


SEGMENTS = [
    # soap = outside colour, inner = inside colour
    dict(n=10, design=0, soap=(0.62, 0.45, 0.92), inner=(1.00, 0.97, 0.90), bg=(0.89, 0.86, 0.97), d0=0.45, d1=0.36),
    dict(n=50, design=0, soap=(0.36, 0.80, 0.66), inner=(1.00, 0.88, 0.40), bg=(0.86, 0.95, 0.91), d0=0.20, d1=0.13),
    dict(n=100, design=0, soap=(1.00, 0.50, 0.62), inner=(0.62, 0.86, 1.00), bg=(0.99, 0.90, 0.90), d0=0.125, d1=0.09),
]
INTRO, HOLD, TRANS, OUTRO = 0.0, 0.6, 1.3, 2.6   # cutting starts on frame 0


# ---------- resting angles: each slice leans on the previous one (2-D SAT collision) ----------
def poly(px, a, th):
    ca, sa = math.cos(a), math.sin(a)
    pts = [(-th, 0), (0, 0), (0, H), (-th, H)]
    return [(px + x * ca + y * sa, -x * sa + y * ca) for x, y in pts]


def overlap(P, Q):
    for poly_ in (P, Q):
        for i in range(4):
            x1, y1 = poly_[i]; x2, y2 = poly_[(i + 1) % 4]
            nx, ny = y2 - y1, x1 - x2
            pa = [nx * x + ny * y for x, y in P]; qa = [nx * x + ny * y for x, y in Q]
            if max(pa) < min(qa) + 1e-7 or max(qa) < min(pa) + 1e-7:
                return False
    return True


def rest_angles(n, th, d):
    ang = [math.pi / 2]                       # first slice has nothing to lean on: lies flat
    for j in range(1, n):
        prev = poly(d, ang[-1], th)           # previous slice sits d to the right
        a = 0.0; step = math.radians(0.25)
        while a + step <= math.pi / 2 and not overlap(poly(0.0, a + step, th), prev):
            a += step
        ang.append(a)
    return ang


def build():
    t = INTRO
    for si, s in enumerate(SEGMENTS):
        n = s["n"]
        s["th"] = (L - KEEP) / n
        s["d"] = s["th"] + LEAN_GAP
        s["X"] = SEG_DX * si
        s["ang"] = rest_angles(n, s["th"], s["d"])
        chops = []
        for k in range(n):
            D = s["d0"] + (s["d1"] - s["d0"]) * k / max(1, n - 1)
            chops.append(dict(t0=t, contact=t + 0.30 * D, bottom=t + 0.62 * D, t1=t + D,
                              tf=min(0.28, max(0.12, 0.5 * D + 0.07)), D=D))
            t += D
        s["chops"] = chops
        s["end"] = t
        if si < len(SEGMENTS) - 1:
            s["exit"] = t + HOLD
            t = s["exit"] + TRANS
            SEGMENTS[si + 1]["start"] = s["exit"]
        else:
            t += OUTRO
    SEGMENTS[0]["start"] = 0.0
    return t


DURATION = build()
NFRAMES = int(round(DURATION * FPS))


def seg_at(t):
    for si in range(len(SEGMENTS) - 1, -1, -1):
        if t >= SEGMENTS[si]["start"]:
            return si
    return 0


def chops_done(s, t):
    return sum(1 for c in s["chops"] if t >= c["bottom"])


def bar_end(s, k):
    return L / 2 - k * s["th"]


def cut_x_smooth(s, t):
    """continuous cut position for the camera to follow"""
    k = 0.0
    for c in s["chops"]:
        k += ease((t - c["bottom"] + 0.15) / 0.3)
    return s["X"] + L / 2 - k * s["th"]


def boxes(si, t):
    """List of soap boxes: center (n,3), half (n,3), theta (n,), ext flags (n,6)."""
    s = SEGMENTS[si]
    th, d, X = s["th"], s["d"], s["X"]
    k = chops_done(s, t)
    C, Hh, TH, EXT, XL = [], [], [], [], []
    e = bar_end(s, k)
    C.append([X + (-L / 2 + e) / 2, H / 2, 0.0]); Hh.append([(e + L / 2) / 2, H / 2, W / 2]); TH.append(0.0)
    EXT.append([True, k == 0, True, True, True, True]); XL.append((-L / 2 + e) / 2)
    for j in range(k):                      # slice j (0-based), cut by chop j
        c = s["chops"][j]
        pivot = bar_end(s, j)               # its right/bottom edge when it was cut
        for m in range(j + 1, k):
            pivot += (d - th) * ease_out((t - s["chops"][m]["bottom"]) / (0.8 * s["chops"][m]["tf"]))
        a_rest = s["ang"][j]
        tau = t - c["bottom"]
        x = min(1.0, tau / c["tf"])
        a = a_rest * x * x                  # gravity-like tip
        if tau > c["tf"]:                   # tiny settle bounce
            tb = tau - c["tf"]
            if tb < 0.12:
                a = a_rest - min(math.radians(5), 0.08 * a_rest) * math.sin(math.pi * tb / 0.12)
        ca, sa = math.cos(a), math.sin(a)
        lx, ly = -th / 2, H / 2
        cx = pivot + lx * ca + ly * sa; cy = -lx * sa + ly * ca
        C.append([X + cx, cy, 0.0]); Hh.append([th / 2, H / 2, W / 2]); TH.append(-a)
        EXT.append([False, j == 0, True, True, True, True])
        XL.append(bar_end(s, j + 1) + th / 2)
    return np.array(C), np.array(Hh), np.array(TH), np.array(EXT), np.array(XL)


def knife(si, t):
    s = SEGMENTS[si]
    ch = s["chops"]
    if t < ch[0]["t0"] - 0.5 or t > ch[-1]["t1"] + 0.6:
        return None
    ci = 0
    for i, c in enumerate(ch):
        if t >= c["t0"]: ci = i
    c = ch[ci]
    pos = bar_end(s, ci + 1)
    high = H + min(0.38, max(0.07, 0.55 * c["D"]))
    if t < c["t0"]:
        lift = high + 2.2 * (1 - ease((t - (c["t0"] - 0.5)) / 0.5))
        if si == 0: lift = high      # video opens with the knife already poised
    elif t < c["contact"]:
        lift = high - (high - H) * ease((t - c["t0"]) / (c["contact"] - c["t0"]))
    elif t < c["bottom"]:
        x = (t - c["contact"]) / (c["bottom"] - c["contact"])
        lift = H * (1 - (0.6 * x + 0.4 * x * x))
    else:
        x = (t - c["bottom"]) / (c["t1"] - c["bottom"])
        lift = high * ease(x)
        if ci < len(ch) - 1:
            pos = pos - s["th"] * ease(x)
        else:
            lift = high + 2.2 * ease((t - c["bottom"]) / 0.7)
    th, bh, bl = 0.007, 0.40, 0.80
    X = s["X"]
    lo = [X + pos - th / 2, lift, -bl / 2 + 0.14]; hi = [X + pos + th / 2, lift + bh, bl / 2 + 0.14]
    hlo = [X + pos - 0.016, lift + 0.08, -bl / 2 + 0.14 - 0.42]; hhi = [X + pos + 0.016, lift + 0.22, -bl / 2 + 0.14]
    return np.array([lo, hlo]), np.array([hi, hhi])


def camera_target_x(t):
    si = seg_at(t)
    s = SEGMENTS[si]
    x = cut_x_smooth(s, t) + 0.30
    if si > 0:
        p = SEGMENTS[si - 1]
        xp = cut_x_smooth(p, t) + 0.30
        e = ease((t - p["exit"]) / TRANS)
        x = xp * (1 - e) + x * e
    return x


def sound_events():
    ev = []
    for si, s in enumerate(SEGMENTS):
        for j, c in enumerate(s["chops"]):
            ev.append(dict(kind="cut", t=c["contact"], t_end=c["bottom"], th=s["th"], n=s["n"], approach=c["t0"]))
            ev.append(dict(kind="land", t=c["bottom"] + c["tf"], th=s["th"], first=(j == 0)))
        if "exit" in s:
            ev.append(dict(kind="whoosh", t=s["exit"], dur=TRANS))
    return ev


if __name__ == "__main__":
    print("duration", round(DURATION, 2), "frames", NFRAMES)
    for s in SEGMENTS:
        print(s["n"], "start", round(s["start"], 2), "end", round(s["end"], 2), "th", round(s["th"], 4),
              "angles deg", [round(math.degrees(a)) for a in s["ang"][:6]], "...", round(math.degrees(s["ang"][-1])))
