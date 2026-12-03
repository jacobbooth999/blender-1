import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter

SRC, TEX, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
K = 2.0
orig = Image.open(SRC).convert('RGB'); W0, H0 = orig.size
fg = orig.resize((int(W0 * K), int(H0 * K)), Image.LANCZOS); W, H = fg.size
P = lambda x, y: (x * K, y * K); L = lambda r: r * K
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

# ---------- real bubble-wrap texture (from the user's close-up photo) ----------
tex = Image.open(TEX).convert('L').crop((0, 1450, 1000, 2000))
TS = 0.40
tex = tex.resize((int(tex.width * TS), int(tex.height * TS)), Image.LANCZOS)
T = np.array(tex).astype(np.float32)
Tb = np.array(Image.fromarray(T.astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))).astype(np.float32)
D = T - Tb; D /= D.std() + 1e-6                                   # high-pass detail: rims + highlights
Dm = np.block([[D, D[:, ::-1]], [D[::-1, :], D[::-1, ::-1]]])      # mirror tile (seamless)
th, tw_ = Dm.shape
def sample(LX, LY, ang, sc=1.0):
    c, s = math.cos(ang), math.sin(ang)
    X = (LX * c + LY * s) / sc; Y = (-LX * s + LY * c) / sc
    return Dm[(Y % th).astype(int), (X % tw_).astype(int)]

# ---------- masks ----------
poly = [(0,900),(0,850),(40,820),(150,790),(255,760),(240,650),(232,560),(205,500),(192,420),(195,300),(205,235),(260,170),(370,90),(470,72),(570,80),(650,130),(720,200),(745,260),(745,380),(735,470),(700,530),(668,560),(662,650),(640,760),(720,790),(860,820),(900,850),(900,900)]
m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([P(x, y) for x, y in poly], fill=255)
sil = np.array(m).astype(np.float32) / 255
# puffy hood: grow outward ~45px with lumpy edge
grow = blurf(sil, 46)
hood = grow > 0.16 + 0.22 * fbm((5, 5), 21, 4)
hoodf = blurf(hood.astype(np.float32), 1.5)
# face opening (soft, slightly irregular)
fcx, fcy = P(452, 585); frx, fry = L(196), L(232)
fr = np.sqrt(((xx - fcx) / frx) ** 2 + ((yy - fcy) / fry) ** 2) + 0.10 * (fbm((6, 6), 31, 3) - 0.5)
opening = 1 - smooth(0.93, 1.0, fr)
wrapf = np.clip(hoodf * (1 - opening), 0, 1)

# ---------- texture coordinates, curved around the head ----------
hcx, hcy = P(468, 430); hrx, hry = L(330), L(420)
u = (xx - hcx) / hrx; v = (yy - hcy) / hry; r = np.sqrt(u * u + v * v) + 1e-6
rr = np.minimum(r, 0.97)
kk = (np.arcsin(rr) / rr - 1) * 0.7 * (1 - smooth(0.85, 1.3, r))
LX = xx + kk * (xx - hcx); LY = yy + kk * (yy - hcy)
# crumple: the film is scrunched, so warp it a lot at mid scale
LX += (fbm((7, 7), 5, 3) - 0.5) * L(40); LY += (fbm((7, 7), 6, 3) - 0.5) * L(40)
d1 = sample(LX, LY, math.radians(23))
d2 = sample(LX * 1.07 + 311, LY * 1.07 + 157, math.radians(-38))
layer = fbm((5, 5), 71, 3)                                          # where 2 layers overlap
detail = d1 * (1 - smooth(0.45, 0.65, layer)) + 0.8 * (d1 + d2) * smooth(0.45, 0.65, layer)

# ---------- twisted strips crossing the shoulders (like the reference) ----------
def band(a, b, wid):
    (x0, y0), (x1, y1) = P(*a), P(*b)
    dxl, dyl = x1 - x0, y1 - y0; n = math.hypot(dxl, dyl)
    along = ((xx - x0) * dxl + (yy - y0) * dyl) / n
    dist = ((xx - x0) * dyl - (yy - y0) * dxl) / n + (fbm((4, 4), 91, 2) - 0.5) * L(16)
    core = 1 - smooth(0.75, 1.0, np.abs(dist) / L(wid))
    return core, along, dist / L(wid)
bands = np.zeros((H, W), np.float32); bdetail = bands.copy(); bstreak = bands.copy()
for a, b, wd in [((-20, 835), (300, 915), 30), ((600, 915), (920, 835), 30), ((-20, 900), (160, 800), 24), ((740, 800), (920, 900), 24)]:
    core, along, dn = band(a, b, wd)
    bands = np.maximum(bands, core)
    # compressed, twisted film: stretched texture along the strip + long shiny streaks
    tw2 = sample(along * 0.45, dn * L(wd) * 1.6, 0.0)
    bdetail = np.where(core > bdetail * 0 + 0.01, np.maximum(bdetail, tw2 * core), bdetail)
    st = np.sin(dn * 5.0 + along / L(60) * 1.3 + 2 * fbm((3, 6), 99, 2))
    bstreak = np.maximum(bstreak, core * np.clip(st, 0, 1) ** 6)
    bstreak = np.maximum(bstreak, core * np.exp(-((np.abs(dn) - 0.9) / 0.08) ** 2))
bm = np.clip(blurf(sil, 6) * 1.3, 0, 1) * (1 - opening) * smooth(P(0, 790)[1], P(0, 830)[1], yy)
bands *= bm; bdetail *= bm; bstreak *= bm

# ---------- composite ----------
src = np.array(fg).astype(np.float32)
# how milky the film is: thicker at the edges of the hood (more layers, grazing view)
edge_dist = blurf(hood.astype(np.float32), 26)
thick = 0.20 + 0.16 * layer + 0.25 * (1 - smooth(0.5, 0.95, edge_dist))
rim = np.exp(-((fr - 1.02) / 0.05) ** 2) * hoodf                   # rolled edge around the face
thick = thick + 0.30 * rim + 0.25 * bands
thick = np.clip(thick, 0, 0.75) * np.maximum(wrapf, bands)
film = np.array([232, 233, 235], np.float32)
out = src * (1 - thick[..., None]) + film * thick[..., None]
# the real bubble detail: bright highlights + darker refractive rims
det = (detail * (1 - bands) + bdetail * 1.3) * np.maximum(wrapf, bands)
hi = np.clip(det, 0, None); lo = np.clip(-det, 0, None)
out = out + (255 - out) * np.clip(hi * 0.30, 0, 0.9)[..., None]
out = out * (1 - np.clip(lo * 0.10, 0, 0.35))[..., None]
out = out + (255 - out) * np.clip(bstreak * 0.55 + rim * 0.25, 0, 1)[..., None]
# soft shadow the hood casts onto the face just inside the opening
shad = smooth(0.70, 0.95, fr) * opening * blurf(hood.astype(np.float32), 8)
out = out * (1 - 0.22 * shad)[..., None]
# faint contact shadow on the wall outside the hood (light from upper left)
outside = (1 - hoodf) * np.roll(np.roll(blurf(hood.astype(np.float32), 20), L(10).__int__(), 0), int(L(8)), 1)
out = out * (1 - 0.18 * outside)[..., None]

res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W0, H0), Image.LANCZOS)
a = np.array(res).astype(np.float32)
wf = np.array(Image.fromarray((np.maximum(wrapf, bands) * 255).astype(np.uint8)).resize((W0, H0), Image.BILINEAR)).astype(np.float32)[..., None] / 255
a += np.random.default_rng(9).normal(0, 2.0, (H0, W0, 1)) * wf
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT)
print('done')
