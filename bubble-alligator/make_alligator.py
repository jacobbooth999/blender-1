import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
W, H = 1600, 1000
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(4)

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def blurf(a, r):
    return np.array(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
def noise(cells, seed):
    g = np.random.default_rng(seed).random(cells).astype(np.float32)
    return np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255

def catmull(pts, n):
    pts = [pts[0]] + pts + [pts[-1]]; out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = map(np.array, pts[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(pts[-2])); return np.array(out, np.float32)

def tube(spine, widths_s, widths_w):
    """Per-pixel nearest-point tube coordinates. Returns s (arc length), q (d/w, -1..1), w, tangent, perp, mask."""
    seg = np.diff(spine, axis=0); seglen = np.hypot(seg[:, 0], seg[:, 1])
    arc = np.concatenate([[0], np.cumsum(seglen)]); total = arc[-1]
    tang = np.gradient(spine, axis=0); tang /= np.hypot(tang[:, 0], tang[:, 1])[:, None]
    wid = np.interp(arc / total, widths_s, widths_w)
    best = np.full((H, W), 1e12, np.float32); idx = np.zeros((H, W), np.int32)
    for i, (cx, cy) in enumerate(spine):
        # signed-width-normalised distance so fat parts win over thin parts nearby
        d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (wid[i] ** 2)
        m = d2 < best; best[m] = d2[m]; idx[m] = i
    c = spine[idx]; t = tang[idx]; p = np.stack([-t[..., 1], t[..., 0]], -1)
    w = wid[idx]
    d = (xx - c[..., 0]) * p[..., 0] + (yy - c[..., 1]) * p[..., 1]
    along = (xx - c[..., 0]) * t[..., 0] + (yy - c[..., 1]) * t[..., 1]
    s = arc[idx] + along
    q = d / w
    rad = np.sqrt(best)
    return dict(s=s, q=q, w=w, t=t, p=p, rad=rad, frac=arc[idx] / total)

# ---------------- shape ----------------
body = tube(catmull([(150, 528), (300, 512), (470, 505), (760, 490), (1010, 505), (1240, 545), (1410, 600), (1545, 575)], 60),
            [0, .03, .10, .155, .19, .23, .36, .50, .60, .75, .90, 1],
            [20, 30, 44, 56, 60, 54, 96, 102, 86, 46, 20, 5])
legs = []
for pts, w0 in [([(640, 545), (690, 600), (668, 645)], 26), ([(1080, 565), (1135, 612), (1112, 650)], 27),   # far legs
                ([(560, 550), (615, 610), (580, 652)], 30), ([(990, 570), (1050, 620), (1010, 660)], 32)]:          # near legs
    legs.append(tube(catmull(pts, 40), [0, .5, .85, 1], [w0, w0 * .8, w0 * .75, w0 * .7]))

def covered(tb, soft=1.5):
    return 1 - smooth(1 - soft / np.maximum(tb['w'], 1), 1.0, tb['rad'])

layers = [(legs[0], 0.55), (legs[1], 0.55), (body, 1.0), (legs[2], 1.0), (legs[3], 1.0)]   # back to front

# ---------------- background: wall + floor, soft ----------------
wall = np.array([170, 186, 199], np.float32); floor = np.array([206, 214, 222], np.float32)
hz = 610
bgf = smooth(hz - 30, hz + 40, yy)[..., None]
bg = wall * (1 - bgf) + floor * bgf
bg *= (1 - 0.10 * (yy / H) * (1 - bgf[..., 0]))[..., None]
vign = 1 - 0.10 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2)
bg *= vign[..., None]
# floor shadow
sh = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sh)
d.ellipse((330, 615, 1350, 690), fill=150)
for fx in (580, 668, 1010, 1112): d.ellipse((fx - 55, 645, fx + 55, 675), fill=210)
d.ellipse((1250, 590, 1560, 640), fill=90)
sh = blurf(np.array(sh) / 255, 22)
bg *= (1 - 0.30 * sh)[..., None]

img = bg.copy()
L = np.array([-0.45, -0.65, 0.62]); L /= np.linalg.norm(L)
Hv = L + np.array([0, 0, 1]); Hv /= np.linalg.norm(Hv)
L2 = np.array([0.7, -0.2, 0.68]); L2 /= np.linalg.norm(L2)
H2 = L2 + np.array([0, 0, 1]); H2 /= np.linalg.norm(H2)
crink = noise((120, 190), 7) - noise((60, 95), 8)

def bubbles(U, V, R, S):
    hs = S * math.sqrt(3) / 2; best = None
    for ox, oy in [(0, 0), (S / 2, hs)]:
        i = np.round((U - ox) / S); j = np.round((V - oy) / (2 * hs))
        du = U - (i * S + ox); dv = V - (j * 2 * hs + oy); dd = du * du + dv * dv
        key = (i * 7.31 + j * 13.7 + ox).astype(np.float32)
        if best is None: best = [dd, du, dv, key]
        else:
            m = dd < best[0]; best = [np.where(m, a, b) for a, b in zip([dd, du, dv, key], best)]
    dd, du, dv, key = best
    jit = (np.sin(key * 12.9898) * 43758.5453) % 1.0
    r = R * (0.93 + 0.12 * jit)
    return du / r, dv / r, np.sqrt(dd) / r, jit

def shade(tb, alpha_scale, is_body):
    global img
    cov = covered(tb) * alpha_scale
    q = np.clip(tb['q'], -0.999, 0.999); w = tb['w']; t = tb['t']; p = tb['p']
    sq = np.sqrt(1 - q * q)
    # tube normal and tangents (x, y, z)
    N = np.stack([p[..., 0] * q, p[..., 1] * q, sq], -1)
    A = np.stack([p[..., 0] * sq, p[..., 1] * sq, -q], -1)
    T = np.stack([t[..., 0], t[..., 1], np.zeros_like(q)], -1)
    U = tb['s']; V = w * np.arcsin(q)
    bu, bv, bt, jit = bubbles(U, V, 11.5, 27.0)
    inb = (bt < 1).astype(np.float32)
    dz = np.sqrt(np.clip(1 - bt ** 2, 0, 1))
    k = 0.9 * inb
    Nb = N * (1 - k[..., None] * (1 - dz[..., None])) + (A * bv[..., None] + T * bu[..., None]) * k[..., None]
    Nb /= np.linalg.norm(Nb, axis=-1, keepdims=True)
    nz = Nb[..., 2]
    # refraction of what's behind
    off = 18 * (1 - sq) + 6 * inb * bt
    sx = np.clip(xx - Nb[..., 0] * off * 2.2, 0, W - 1).astype(int); sy = np.clip(yy - Nb[..., 1] * off * 2.2, 0, H - 1).astype(int)
    behind = img[sy, sx]
    # milky plastic: fresnel + base haze
    fres = 0.13 + 0.70 * (1 - nz) ** 3
    col = behind * (1 - fres[..., None]) + np.array([248, 250, 252]) * fres[..., None]
    # bubble base rings + silhouette darkening (like real clear plastic on a light ground)
    ring = np.exp(-((bt - 0.97) / 0.06) ** 2) * (bt < 1.2)
    col *= (1 - 0.26 * ring)[..., None]
    col *= (1 - 0.30 * smooth(0.80, 0.99, np.abs(q)))[..., None]
    col *= (1 - 0.10 * np.clip(Nb[..., 0] * 0.6 + Nb[..., 1] * 0.8, 0, 1))[..., None]   # side away from light
    col *= (1 + 0.04 * crink)[..., None]
    # speculars
    nh = np.clip((Nb * Hv).sum(-1), 0, 1); nh2 = np.clip((Nb * H2).sum(-1), 0, 1)
    spec = 1.0 * nh ** 220 * (0.7 + 0.6 * jit) + 0.22 * nh ** 25 + 0.35 * nh2 ** 160
    spec += 0.55 * np.exp(-(((bu + 0.33) / 0.17) ** 2 + ((bv + 0.36) / 0.13) ** 2)) * inb * (0.4 + 0.6 * nz)
    edge = np.exp(-((np.abs(q) - 0.93) / 0.03) ** 2) * (tb['q'] < 0)      # thin bright lit edge on top side
    spec += 0.45 * edge
    col = col + (255 - col) * np.clip(spec, 0, 1)[..., None]
    img = img * (1 - cov[..., None]) + col * cov[..., None]
    return cov

covs = [shade(tb, a, tb is body) for tb, a in layers]
bodycov = covs[2]

# ---------------- head details: mouth crease, teeth, eye, nostril ----------------
s, q, w = body['s'], body['q'], body['w']
headlen = 0.20 * body['s'].max()
mouth_q = 0.18 + 0.10 * (s / headlen)
mouthzone = (s < headlen) * bodycov
crease = np.exp(-((q - mouth_q) / 0.035) ** 2) * mouthzone * smooth(0, 15, s)
img *= (1 - 0.45 * crease)[..., None]
img += ((255 - img) * (0.5 * np.exp(-((q - mouth_q + 0.07) / 0.03) ** 2) * mouthzone * smooth(0, 15, s))[..., None])

ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
# find mouth line points in screen space
spine = catmull([(150, 528), (300, 512), (470, 505), (760, 490), (1010, 505), (1240, 545), (1410, 600), (1545, 575)], 60)
seg = np.hypot(*np.diff(spine, axis=0).T); arc = np.concatenate([[0], np.cumsum(seg)])
tang = np.gradient(spine, axis=0); tang /= np.hypot(tang[:, 0], tang[:, 1])[:, None]
wid = np.interp(arc / arc[-1], [0, .03, .10, .155, .19, .23, .36, .50, .60, .75, .90, 1], [20, 30, 44, 56, 60, 54, 96, 102, 86, 46, 20, 5])
def at(sv, qv):
    i = int(np.searchsorted(arc, sv)); i = min(i, len(spine) - 1)
    c = spine[i]; t = tang[i]; pp = np.array([-t[1], t[0]])
    return c + pp * qv * wid[i]
sv = 22.0
while sv < headlen - 25:
    mq = 0.18 + 0.10 * (sv / headlen)
    a = at(sv, mq); b = at(sv + 9, mq); tip = at(sv + 4.5, mq + 0.33)
    up = (sv // 1) % 2 == 0
    od.polygon([tuple(a), tuple(b), tuple(tip)], fill=(255, 255, 255, 235), outline=(150, 160, 170, 200))
    sv += 17 + rng.uniform(-2, 3)
# eye: a raised bubble on top of the head with a marker-drawn pupil
ex, ey = at(0.155 * arc[-1], -0.80)
od.ellipse((ex - 24, ey - 22, ex + 24, ey + 18), fill=(255, 255, 255, 110), outline=(170, 180, 190, 200), width=2)
od.ellipse((ex - 11, ey - 10, ex + 9, ey + 8), fill=(25, 30, 35, 255))
od.ellipse((ex - 6, ey - 7, ex - 1, ey - 2), fill=(255, 255, 255, 255))
od.arc((ex - 26, ey - 30, ex + 26, ey + 4), 200, 340, fill=(255, 255, 255, 230), width=3)
# nostril bump
nx, ny = at(12, -0.85)
od.ellipse((nx - 9, ny - 7, nx + 9, ny + 6), fill=(255, 255, 255, 120), outline=(160, 170, 180, 220), width=2)
ovr = np.array(ov.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)
al = ovr[..., 3:] / 255
img = img * (1 - al) + ovr[..., :3] * al

# back ridge: a row of bigger bubbles (scutes) along the top of the body and tail
rid = Image.new('RGBA', (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rid)
sv = 0.24 * arc[-1]
while sv < 0.93 * arc[-1]:
    i = min(int(np.searchsorted(arc, sv)), len(spine) - 1)
    r = max(5, 0.16 * wid[i] + 4)
    cx, cy = at(sv, -0.97)
    rd.ellipse((cx - r, cy - r * 0.85, cx + r, cy + r * 0.85), fill=(250, 252, 255, 120), outline=(165, 175, 185, 210), width=2)
    rd.ellipse((cx - r * 0.55, cy - r * 0.6, cx - r * 0.1, cy - r * 0.2), fill=(255, 255, 255, 230))
    sv += 2.1 * r + 3
rr = np.array(rid.filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)
al = rr[..., 3:] / 255
img = img * (1 - al) + rr[..., :3] * al

# toes
toe = Image.new('RGBA', (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(toe)
for fx, fy, sc in [(580, 652, 1), (1010, 660, 1), (668, 645, .85), (1112, 650, .85)]:
    for dx in (-30, -12, 8):
        td.ellipse((fx + dx * sc - 9 * sc, fy - 2, fx + dx * sc + 9 * sc, fy + 13 * sc), fill=(248, 250, 252, int(170 * sc)), outline=(160, 170, 180, int(210 * sc)), width=2)
        td.ellipse((fx + dx * sc - 5 * sc, fy + 1, fx + dx * sc - 1 * sc, fy + 5), fill=(255, 255, 255, 230))
tt = np.array(toe.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)
al = tt[..., 3:] / 255
img = img * (1 - al) + tt[..., :3] * al

img += np.random.default_rng(9).normal(0, 1.4, (H, W, 1))
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).crop((40, 240, 1600, 880)).save(OUT)
print('done')
