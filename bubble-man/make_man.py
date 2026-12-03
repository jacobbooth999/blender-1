import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
K = 2.0
orig = Image.open(SRC).convert('RGB')
W0, H0 = orig.size
fg = orig.resize((int(W0 * K), int(H0 * K)), Image.LANCZOS)
W, H = fg.size
P = lambda x, y: (x * K, y * K)
L = lambda r: r * K
rng = np.random.default_rng(3)

poly = [(0,900),(0,850),(40,820),(150,790),(255,760),(240,650),(232,560),(205,500),(192,420),(195,300),(205,235),(260,170),(370,90),(470,72),(570,80),(650,130),(720,200),(745,260),(745,380),(735,470),(700,530),(668,560),(662,650),(640,760),(720,790),(860,820),(900,850),(900,900)]
m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([P(x, y) for x, y in poly], fill=255)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def noise(cells, seed):
    g = np.random.default_rng(seed).random(cells).astype(np.float32)
    return np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
def fbm(base, seed, oct=4):
    acc = 0; amp = 1; tot = 0
    for o in range(oct):
        acc = acc + amp * noise((max(2, int(base[0] * 2 ** o)), max(2, int(base[1] * 2 ** o))), seed + o); tot += amp; amp *= .5
    return acc / tot
def blurf(a, r):
    return np.array(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

sil = np.array(m).astype(np.float32) / 255
dil = blurf(sil, 16)
wrap = dil > 0.10 + 0.25 * fbm((6, 9), 21, 4)
wrapf = blurf(wrap.astype(np.float32), 1.0)

# ---------- surface normals: ellipsoid head + cylinder shoulders ----------
hcx, hcy = P(468, 420); hrx, hry = L(300), L(400)
u = (xx - hcx) / hrx; v = (yy - hcy) / hry
hz = np.sqrt(np.clip(1 - u * u - v * v, 0.0, 1))
tcx, trx = P(450, 0)[0], L(520)
tu = np.clip((xx - tcx) / trx, -0.99, 0.99)
tz = np.sqrt(1 - tu * tu)
tw = smooth(P(0, 740)[1], P(0, 810)[1], yy)                        # 0 = head, 1 = shoulders
Nx = (1 - tw) * u + tw * tu * 0.9
Ny = (1 - tw) * v + tw * (-0.25)
Nz = (1 - tw) * hz + tw * tz
# outside the body the film turns away from camera (grazing)
edge_fall = blurf(sil, 10)
Nz = Nz * (0.65 + 0.35 * edge_fall)
n = np.sqrt(Nx ** 2 + Ny ** 2 + Nz ** 2) + 1e-6
Nx, Ny, Nz = Nx / n, Ny / n, Nz / n

# ---------- bubble lattice curved over the head ----------
LX, LY = xx.copy(), yy.copy()
r = np.sqrt(u * u + v * v) + 1e-6; rr = np.minimum(r, 0.97)
kk = (np.arcsin(rr) / rr - 1) * 0.8 * (1 - smooth(0.8, 1.3, r)) * (1 - tw)
LX += kk * (xx - hcx); LY += kk * (yy - hcy)
LX += tw * (np.arcsin(tu) * trx - (xx - tcx)) * 0.8
LX += (fbm((4, 4), 5, 2) - 0.5) * L(6); LY += (fbm((4, 4), 6, 2) - 0.5) * L(6)

S, R0 = L(27.0), L(11.6); hs = S * math.sqrt(3) / 2
rot = math.radians(4)
X = LX * math.cos(rot) + LY * math.sin(rot); Y = -LX * math.sin(rot) + LY * math.cos(rot)
best = None
for ox, oy in [(0, 0), (S / 2, hs)]:
    i = np.round((X - ox) / S); j = np.round((Y - oy) / (2 * hs))
    dx = X - (i * S + ox); dy = Y - (j * 2 * hs + oy); dd = dx * dx + dy * dy
    key = (i * 7.31 + j * 13.7 + ox).astype(np.float32)
    if best is None: best = [dd, dx, dy, key]
    else:
        mm = dd < best[0]; best = [np.where(mm, a, b) for a, b in zip([dd, dx, dy, key], best)]
dd, dx, dy, key = best
jit = (np.sin(key * 12.9898) * 43758.5453) % 1.0
R = R0 * (0.92 + 0.14 * jit)
t = np.sqrt(dd) / R

# ---------- folds: a few long ones + bunched wrinkles at the neck ----------
def foldline(a, b, wid, wob):
    (x0, y0), (x1, y1) = P(*a), P(*b)
    dxl, dyl = x1 - x0, y1 - y0; nn = math.hypot(dxl, dyl)
    along = ((xx - x0) * dxl + (yy - y0) * dyl) / nn
    dist = ((xx - x0) * dyl - (yy - y0) * dxl) / nn + wob
    fade = smooth(0, 0.2 * nn, along) * smooth(0, 0.2 * nn, nn - along)
    return np.exp(-(dist / wid) ** 2) * fade, np.clip(dist / wid, -3, 3) * fade
wob = (fbm((4, 4), 41, 3) - 0.5) * L(14)
folds = [((160, 230), (760, 150)), ((560, 70), (770, 500)), ((0, 812), (900, 772))]
for k in range(7):                                             # neck bunching: short, varied wrinkles
    cxw, cyw = rng.uniform(290, 610), rng.uniform(700, 790)
    ln, an = rng.uniform(60, 130), math.radians(rng.uniform(-18, 18))
    folds.append(((cxw - ln * math.cos(an), cyw - ln * math.sin(an)), (cxw + ln * math.cos(an), cyw + ln * math.sin(an))))
ridge = np.zeros((H, W), np.float32); side = ridge.copy(); flatz = ridge.copy()
for a, b in folds:
    g, d = foldline(a, b, L(2.2), wob)
    ridge = np.maximum(ridge, g)
    gw, dw = foldline(a, b, L(8), wob)
    flatz = np.maximum(flatz, gw)
    side += np.exp(-((dw - 1.2) ** 2)) * 0.6 - np.exp(-((dw + 1.2) ** 2)) * 0.6
ridge *= wrap; flatz *= wrap; side *= wrap

bub = ((t < 1) & wrap).astype(np.float32) * (1 - 0.85 * flatz)

# ---------- combined normal: surface + bubble dome ----------
bnx, bny = dx / R, dy / R
dome = np.sqrt(np.clip(1 - t ** 2, 0, 1))
amp = 1.5 * bub
cx_ = Nx + amp * bnx * (1 - Nz * 0.2); cy_ = Ny + amp * bny * (1 - Nz * 0.2); cz_ = Nz * (1 - 0.5 * amp * (1 - dome))
nn_ = np.sqrt(cx_ ** 2 + cy_ ** 2 + cz_ ** 2) + 1e-6
cx_, cy_, cz_ = cx_ / nn_, cy_ / nn_, cz_ / nn_

src = np.array(fg).astype(np.float32)
# subtle refraction (no strong magnification)
disp = L(2.6) * bub
sx = np.clip(xx - bnx * disp * dome, 0, W - 1).astype(int); sy = np.clip(yy - bny * disp * dome, 0, H - 1).astype(int)
out = src[sy, sx] * bub[..., None] + src * (1 - bub[..., None])

# fresnel: clear facing camera, milky at grazing angles
fres = 0.03 + 0.55 * (1 - cz_) ** 3
fres = fres * (1 - 0.6 * flatz) + 0.12 * flatz
env = np.array([226, 228, 232], np.float32)
out = out * (1 - fres[..., None] * wrapf[..., None]) + env * (fres * wrapf)[..., None]

# key light (soft box above camera) + fill: blinn-phong
def hvec(lx, ly, lz):
    hx, hy, hz2 = lx, ly, lz + 1; nrm = math.sqrt(hx * hx + hy * hy + hz2 * hz2); return hx / nrm, hy / nrm, hz2 / nrm
h1 = hvec(0.10, -0.55, 0.83); h2 = hvec(-0.6, -0.2, 0.77)
nh1 = np.clip(cx_ * h1[0] + cy_ * h1[1] + cz_ * h1[2], 0, 1)
nh2 = np.clip(cx_ * h2[0] + cy_ * h2[1] + cz_ * h2[2], 0, 1)
h3 = hvec(0.0, 0.0, 1.0)
nh3 = np.clip(cx_ * h3[0] + cy_ * h3[1] + cz_ * h3[2], 0, 1)
spec = 0.95 * nh1 ** 180 + 0.30 * nh1 ** 30 * bub + 0.35 * nh2 ** 120 + 0.22 * nh3 ** 700 * bub + 0.5 * np.exp(-(((bnx + 0.30) / 0.17) ** 2 + ((bny + 0.38) / 0.13) ** 2)) * bub
spec *= (0.75 + 0.5 * jit) * wrapf
# faint refractive ring at the bubble base
ring = np.exp(-((t - 0.97) / 0.05) ** 2) * wrap * (1 - flatz)
out *= (1 - 0.10 * ring)[..., None]
out *= (1 - 0.06 * np.clip(bnx + bny, 0, 1) * bub * dome)[..., None]   # caustic shading in the dome
# folds: bright ridge + soft shading either side
out *= (1 - 0.10 * np.clip(side, 0, 1))[..., None]
spec += ridge * 0.22 + np.clip(-side, 0, 1) * 0.06
# film edge
fe = np.clip(1 - np.abs(wrapf - 0.5) * 2, 0, 1)
spec += fe * 0.35
# blur the added light slightly so it matches the photo's softness
spec = blurf(np.clip(spec, 0, 1), 0.9)
out = out + (255 - out) * spec[..., None]
res = src * (1 - wrapf[..., None]) + out * wrapf[..., None]

img = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).resize((W0, H0), Image.LANCZOS)
a = np.array(img).astype(np.float32)
wf0 = np.array(Image.fromarray((wrapf * 255).astype(np.uint8)).resize((W0, H0), Image.BILINEAR)).astype(np.float32)[..., None] / 255
grain = np.random.default_rng(9).normal(0, 2.2, (H0, W0, 1))
a = a + grain * wf0
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT, quality=95)
print('done')
