import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
W, H = 1920, 1080
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(11)

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def blurf(a, r):
    return np.array(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
def noise(cells, seed):
    g = np.random.default_rng(seed).random(cells).astype(np.float32)
    return np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
def fbm(base, seed, oct=4):
    acc = 0; amp = 1; tot = 0
    for o in range(oct):
        acc = acc + amp * noise((max(2, int(base[0] * 2 ** o)), max(2, int(base[1] * 2 ** o))), seed + o); tot += amp; amp *= .5
    return acc / tot

def catmull(pts, n):
    pts = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = map(np.array, pts[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-2])); return np.array(out, np.float32)

class Tube:
    def __init__(self, pts, n, prof_s, prof_w, bottom_scale=1.0, crest=None, seed=0):
        sp = catmull(pts, n)
        seg = np.hypot(*np.diff(sp, axis=0).T); arc = np.concatenate([[0], np.cumsum(seg)]); tot = arc[-1]
        tg = np.gradient(sp, axis=0); tg /= np.hypot(tg[:, 0], tg[:, 1])[:, None]
        wb = np.interp(arc / tot, prof_s, prof_w)
        wt = wb.copy()
        if crest is not None: wt = wb * (1 + crest(arc, tot))
        wbot = wb * bottom_scale
        self.sp, self.arc, self.tot, self.tg, self.wt, self.wbot = sp, arc, tot, tg, wt, wbot
        pad = max(wt.max(), wbot.max()) * 1.3
        x0 = int(max(0, sp[:, 0].min() - pad)); x1 = int(min(W, sp[:, 0].max() + pad))
        y0 = int(max(0, sp[:, 1].min() - pad)); y1 = int(min(H, sp[:, 1].max() + pad))
        self.box = (slice(y0, y1), slice(x0, x1))
        X, Y = xx[self.box], yy[self.box]
        best = np.full(X.shape, 1e12, np.float32); idx = np.zeros(X.shape, np.int32)
        wavg = 0.5 * (wt + wbot)
        for i, (cx, cy) in enumerate(sp):
            d2 = ((X - cx) ** 2 + (Y - cy) ** 2) / (wavg[i] ** 2)
            m = d2 < best; best[m] = d2[m]; idx[m] = i
        c = sp[idx]; t = tg[idx]; p = np.stack([-t[..., 1], t[..., 0]], -1)
        d = (X - c[..., 0]) * p[..., 0] + (Y - c[..., 1]) * p[..., 1]
        al = (X - c[..., 0]) * t[..., 0] + (Y - c[..., 1]) * t[..., 1]
        w = np.where(d < 0, wt[idx], wbot[idx])
        self.q = d / w; self.w = w; self.t = t; self.p = p
        self.s = arc[idx] + al; self.frac = arc[idx] / tot
        endcap = al / wavg[idx]
        self.r = np.sqrt(self.q ** 2 + endcap ** 2)
        self.cov = 1 - smooth(1 - 1.6 / np.maximum(w, 1), 1.0, self.r)
    def at(self, sv, qv):
        i = min(int(np.searchsorted(self.arc, sv)), len(self.sp) - 1)
        c = self.sp[i]; t = self.tg[i]; pp = np.array([-t[1], t[0]])
        return c + pp * qv * (self.wt[i] if qv < 0 else self.wbot[i])

# ------------- the alligator -------------
def crest(arc, tot):
    f = arc / tot
    amp = 0.10 * smooth(0.22, 0.30, f) + 0.20 * smooth(0.55, 0.70, f) * (1 - smooth(0.9, 1.0, f))
    per = 40 + 14 * (1 - f)
    return amp * np.abs(np.sin(np.pi * arc / per)) ** 0.6

body = Tube([(60, 600), (300, 585), (600, 560), (980, 540), (1320, 560), (1560, 625), (1730, 735), (1765, 865), (1650, 955), (1480, 985)], 70,
            [0, .025, .07, .12, .165, .20, .25, .38, .50, .60, .70, .82, .93, 1],
            [40, 50, 58, 66, 84, 94, 148, 172, 172, 155, 115, 70, 32, 8],
            bottom_scale=0.92, crest=crest)

legs = [  # (points, width, alpha)
    ([(870, 640), (945, 705), (918, 770)], 42, 0.6),       # far front
    ([(1440, 665), (1520, 725), (1490, 790)], 48, 0.6),    # far hind
    ([(720, 650), (805, 738), (762, 805)], 56, 1.0),       # near front
    ([(1260, 672), (1385, 748), (1330, 812)], 64, 1.0),    # near hind
]
leg_tubes = [(Tube(p, 40, [0, .45, .8, 1], [w, w * .8, w * .7, w * .62], seed=k), a) for k, (p, w, a) in enumerate(legs)]
toes = []
for (pts, w, a) in legs:
    fx, fy = pts[-1]
    sc = w / 44
    for k, ang in enumerate([-160, -128, -96, -60]):
        a_ = math.radians(ang); ln = (30 + 6 * (k % 2)) * sc
        p0 = (fx + 6 * math.cos(a_) * sc, fy + 4)
        p1 = (fx + ln * math.cos(a_) * 0.95, fy + 10 * sc + 4 * abs(math.sin(a_)))
        toes.append((Tube([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + 2), p1], 10, [0, 1], [9 * sc, 6 * sc]), a, p1, a_))

# ------------- studio background -------------
top = np.array([96, 110, 124], np.float32); mid = np.array([150, 162, 174], np.float32); flo = np.array([196, 203, 210], np.float32)
g = yy / H
bg = np.where((g < 0.55)[..., None], top + (mid - top) * smooth(0, 0.55, g)[..., None], mid + (flo - mid) * smooth(0.5, 0.9, g)[..., None])
bg *= (1 - 0.18 * (((xx - W * 0.45) / W) ** 2 * 1.6 + ((yy - H * 0.55) / H) ** 2))[..., None]
# shadow + caustics
sh = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sh)
d.ellipse((260, 700, 1600, 850), fill=150)
d.ellipse((1450, 880, 1820, 1040), fill=110)
d.ellipse((1560, 700, 1820, 900), fill=90)
for (pts, w, a) in legs: fx, fy = pts[-1]; d.ellipse((fx - 75, fy + 2, fx + 60, fy + 34), fill=int(230 * a))
sh = blurf(np.array(sh) / 255, 26)
ao = blurf((np.array(sh) > 0).astype(np.float32), 4)
bg *= (1 - 0.42 * sh)[..., None]
caus = np.clip((fbm((40, 70), 61, 3) - 0.62) / 0.12, 0, 1) ** 2 * sh
bg += (255 - bg) * (0.10 * blurf(caus, 3))[..., None]
img = bg.copy()

# ------------- plastic shading -------------
def nrm(v): v = np.array(v, np.float32); return v / np.linalg.norm(v)
Lk = nrm([-0.45, -0.70, 0.55]); Hk = nrm(Lk + np.array([0, 0, 1]))
Lr = nrm([0.85, -0.35, 0.40]); Hr = nrm(Lr + np.array([0, 0, 1]))
crink = fbm((90, 160), 7, 2) - 0.5
streaks = fbm((14, 9), 31, 3)

def lattice(U, V, S, R, ou, ov):
    hs = S * math.sqrt(3) / 2; best = None
    U = U + ou; V = V + ov
    for ox, oy in [(0, 0), (S / 2, hs)]:
        i = np.round((U - ox) / S); j = np.round((V - oy) / (2 * hs))
        du = U - (i * S + ox); dv = V - (j * 2 * hs + oy); dd = du * du + dv * dv
        key = (i * 7.31 + j * 13.7 + ox + ou * 0.37).astype(np.float32)
        if best is None: best = [dd, du, dv, key]
        else:
            m = dd < best[0]; best = [np.where(m, a, b) for a, b in zip([dd, du, dv, key], best)]
    dd, du, dv, key = best
    jit = (np.sin(key * 12.9898) * 43758.5453) % 1.0
    r = R * (0.88 + 0.22 * jit)
    return du / r, dv / r, np.sqrt(dd) / r, jit

def shade(tb, alpha, S=21.0, R=8.6, seams=True, tapes=()):
    global img
    bx = tb.box
    q = np.clip(tb.q, -0.999, 0.999); w = tb.w; t = tb.t; p = tb.p
    sq = np.sqrt(1 - q * q)
    N = np.stack([p[..., 0] * q, p[..., 1] * q, sq], -1)
    A = np.stack([p[..., 0] * sq, p[..., 1] * sq, -q], -1)
    T = np.stack([t[..., 0], t[..., 1], np.zeros_like(q)], -1)
    U = tb.s; V = w * np.arcsin(q)
    # wound strips of wrap: helical seams with a different bubble offset per strip
    circ = V / (math.pi * np.maximum(w, 1))
    z = U / 150.0 + 0.85 * circ
    k = np.floor(z); f = z - k
    ou = (k * 7.7) % S; ov = (k * 5.3) % S
    bu, bv, bt, jit = lattice(U, V, S, R, ou, ov)
    popped = (jit < 0.035).astype(np.float32)
    inb = (bt < 1).astype(np.float32) * (1 - popped)
    seam = np.exp(-(f / 0.012) ** 2) + np.exp(-((1 - f) / 0.012) ** 2) if seams else 0 * f
    overlap = (smooth(0.0, 0.01, f) * (1 - smooth(0.05, 0.075, f))) if seams else 0 * f
    tapez = np.zeros_like(q)
    for s0, tw in tapes:
        tapez = np.maximum(tapez, 1 - smooth(tw * 0.85, tw, np.abs(U - s0)))
    inb *= (1 - 0.75 * tapez)
    dz = np.sqrt(np.clip(1 - bt ** 2, 0, 1))
    kk = 0.95 * inb
    Nb = N * (1 - kk[..., None] * (1 - dz[..., None])) + (A * bv[..., None] + T * bu[..., None]) * kk[..., None]
    Nb = Nb + 0.10 * crink[bx][..., None] * np.stack([np.ones_like(q), -np.ones_like(q), np.zeros_like(q)], -1) * (1 - inb[..., None])
    Nb /= np.linalg.norm(Nb, axis=-1, keepdims=True)
    nz = Nb[..., 2]
    # refraction
    off = 22 * (1 - sq) + 7 * inb * bt
    Yb, Xb = yy[bx], xx[bx]
    sx = np.clip(Xb - Nb[..., 0] * off * 2.2, 0, W - 1).astype(int); sy = np.clip(Yb - Nb[..., 1] * off * 2.2, 0, H - 1).astype(int)
    behind = img[sy, sx]
    fres = 0.10 + 0.72 * (1 - nz) ** 3 + 0.10 * overlap + 0.06 * tapez
    col = behind * (1 - fres[..., None]) + np.array([244, 247, 250]) * fres[..., None]
    col = col * (1 - 0.05 * tapez[..., None]) + np.array([255, 240, 200]) * (0.05 * tapez)[..., None]
    ring = np.exp(-((bt - 0.96) / 0.07) ** 2) * (1 - popped) * (1 - 0.7 * tapez)
    col *= (1 - 0.24 * ring)[..., None]
    col *= (1 - 0.35 * smooth(0.82, 0.995, np.abs(q)))[..., None]
    lam = np.clip((Nb * Lk).sum(-1), 0, 1)
    col *= (0.86 + 0.16 * lam)[..., None]
    col *= (1 - 0.18 * seam)[..., None]
    nh = np.clip((Nb * Hk).sum(-1), 0, 1); nr = np.clip((Nb * Hr).sum(-1), 0, 1)
    spec = 1.0 * nh ** 260 * (0.6 + 0.7 * jit) + 0.20 * nh ** 22 + 0.55 * nr ** 140
    spec += 0.45 * np.exp(-(((bu + 0.32) / 0.16) ** 2 + ((bv + 0.36) / 0.12) ** 2)) * inb * (0.35 + 0.65 * nz)
    spec += 0.55 * np.exp(-((np.abs(q) - 0.94) / 0.03) ** 2) * (tb.q < 0)            # lit top edge
    spec += 0.35 * np.exp(-((tb.q - 0.95) / 0.04) ** 2) * smooth(0.3, 0.9, np.clip(-Nb[..., 0], 0, 1) * 0 + 1) * 0.0
    spec += 0.45 * np.roll(seam, 2, 0) + 0.25 * popped * np.clip(crink[bx] * 4, 0, 1)
    st = streaks[bx]
    spec += (0.22 * np.exp(-((st - 0.55) / 0.02) ** 2) + 0.35 * tapez * np.exp(-((st - 0.45) / 0.05) ** 2)) * (0.5 + 0.5 * nz)
    spec += 0.30 * (np.exp(-((np.abs(U - np.array([s for s, _ in tapes] or [-1e9])[:, None, None]) - np.array([tw for _, tw in tapes] or [1])[:, None, None]) / 1.5) ** 2)).max(0) if tapes else 0
    col = col + (255 - col) * np.clip(spec, 0, 1)[..., None]
    cov = tb.cov * alpha
    img[bx] = img[bx] * (1 - cov[..., None]) + col * cov[..., None]

for tb, a in leg_tubes[:2]: shade(tb, a, seams=False)
for tb, a, _, _ in toes[:8]: shade(tb, a, S=15, R=6, seams=False)
shade(body, 1.0, tapes=[(0.235 * body.tot, 26), (0.77 * body.tot, 24)])
for tb, a in leg_tubes[2:]: shade(tb, a, seams=False)
for tb, a, _, _ in toes[8:]: shade(tb, a, S=15, R=6, seams=False)

# ------------- details: jaw line, teeth, eye, nostrils, claws -------------
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
headlen = 0.205 * body.tot
def jawq(sv): return 0.26 + 0.10 * (sv / headlen) + 0.05 * math.sin(sv / headlen * math.pi * 2.2)
pts = [tuple(body.at(sv, jawq(sv))) for sv in np.linspace(14, headlen, 80)]
od.line(pts, fill=(70, 80, 92, 150), width=3)
od.line([(x, y - 3) for x, y in pts], fill=(255, 255, 255, 120), width=2)
sv = 24.0; up = False
while sv < headlen - 30:
    jq = jawq(sv); size = 9 + 7 * math.sin(min(1, sv / headlen) * math.pi) + rng.uniform(-2, 3)
    a = body.at(sv - size * 0.45, jq); b = body.at(sv + size * 0.45, jq)
    tip = body.at(sv, jq + (-1 if up else 1) * size / body.wt[min(int(np.searchsorted(body.arc, sv)), len(body.sp) - 1)] * 1.25)
    od.polygon([tuple(a), tuple(b), tuple(tip)], fill=(248, 250, 252, 215), outline=(135, 145, 158, 210))
    mid_ = (a + b) / 2 * 0.5 + tip * 0.5
    od.line([tuple(a * 0.7 + tip * 0.3), tuple(mid_)], fill=(255, 255, 255, 240), width=2)
    sv += size * 1.15 + rng.uniform(0, 4); up = not up
# eye: raised dome on top of the head holding a dark glossy bead
ex, ey = body.at(0.158 * body.tot, -0.86)
od.ellipse((ex - 30, ey - 28, ex + 30, ey + 12), fill=(230, 236, 242, 70), outline=(120, 132, 146, 190), width=3)
od.ellipse((ex - 14, ey - 15, ex + 12, ey + 5), fill=(22, 26, 30, 255))
od.ellipse((ex - 3, ey - 15, ex + 1, ey + 3), fill=(70, 78, 60, 255))
od.ellipse((ex - 10, ey - 15, ex - 3, ey - 9), fill=(255, 255, 255, 255))
for dx in (0, 18):
    nx, ny = body.at(18 + dx, -0.9)
    od.ellipse((nx - 9, ny - 8, nx + 9, ny + 5), fill=(240, 244, 248, 130), outline=(120, 132, 146, 220), width=2)
    od.ellipse((nx - 4, ny - 3, nx + 2, ny + 1), fill=(60, 66, 74, 200))
for tb, a, p1, a_ in toes:
    cx, cy = p1; dx, dy = math.cos(a_) * 9, 4
    od.polygon([(cx - 3, cy - 4), (cx + 3, cy + 3), (cx + dx, cy + dy + 4)], fill=(250, 250, 248, int(220 * a)), outline=(120, 130, 140, int(200 * a)))
ovr = np.array(ov.filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)
al = ovr[..., 3:] / 255
img = img * (1 - al) + ovr[..., :3] * al

# soft depth of field on the far tail tip and a touch of bloom on highlights
lum = img.mean(-1) / 255
bloom = blurf(np.clip((lum - 0.88) / 0.12, 0, 1), 6)
img = img + (255 - img) * (0.25 * bloom)[..., None]
img += np.random.default_rng(9).normal(0, 1.6, (H, W, 1))
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(OUT)
print('done')
