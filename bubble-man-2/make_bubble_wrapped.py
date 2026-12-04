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
TS = 0.27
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
poly = [(250,731),(232,695),(170,680),(145,655),(137,600),(145,540),(165,490),(172,450),(185,400),(205,372),(250,350),(295,330),(305,300),(300,258),(292,220),(293,195),(298,160),(296,125),(320,98),(365,86),(410,95),(437,125),(440,190),(438,220),(428,240),(420,270),(425,300),(470,315),(520,340),(545,380),(548,430),(545,520),(533,530),(525,600),(515,660),(520,731)]
m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([P(x, y) for x, y in poly], fill=255)
sil = np.array(m).astype(np.float32) / 255
# puffy hood: grow outward ~45px with lumpy edge
grow = blurf(sil, 14)
hood = grow > 0.20 + 0.05 * fbm((4, 4), 21, 2)
hx, hy = P(366, 202); hr = np.sqrt(((xx - hx) / L(114)) ** 2 + ((yy - hy) / L(128)) ** 2) + 0.07 * (fbm((6, 6), 23, 3) - 0.5)
hood = hood | (hr < 1.0)
headzone = 1 - smooth(0.95, 1.12, hr)
hoodf = blurf(hood.astype(np.float32), 1.2)
# face opening (soft, slightly irregular)
fcx, fcy = P(366, 206); frx, fry = L(66), L(92)
fr = np.sqrt(((xx - fcx) / frx) ** 2 + ((yy - fcy) / fry) ** 2) + 0.025 * (fbm((8, 8), 31, 3) - 0.5)
opening = 1 - smooth(0.975, 1.0, fr)
wrapf = np.clip(hoodf * (1 - opening), 0, 1)

# ---------- texture coordinates, curved around the head ----------
hcx, hcy = P(366, 200); hrx, hry = L(105), L(130)
u = (xx - hcx) / hrx; v = (yy - hcy) / hry; r = np.sqrt(u * u + v * v) + 1e-6
rr = np.minimum(r, 0.97)
kk = (np.arcsin(rr) / rr - 1) * 0.5 * (1 - smooth(0.8, 1.02, r))
LX = xx + kk * (xx - hcx); LY = yy + kk * (yy - hcy)
# crumple: the film is scrunched, so warp it a lot at mid scale
LX += (fbm((5, 5), 5, 2) - 0.5) * L(14) + headzone * (fbm((10, 10), 15, 3) - 0.5) * L(34)
LY += (fbm((5, 5), 6, 2) - 0.5) * L(14) + headzone * (fbm((10, 10), 16, 3) - 0.5) * L(34)
d1 = sample(LX, LY, math.radians(23))
d2 = sample(LX * 1.07 + 311, LY * 1.07 + 157, math.radians(-38))
layer = fbm((5, 5), 71, 3)                                          # where 2 layers overlap
detail = d1 * (1 - 0.35 * smooth(0.5, 0.7, layer)) + 0.35 * d2 * smooth(0.5, 0.7, layer)

# ---------- twisted strips crossing the shoulders (like the reference) ----------
def band(a, b, wid):
    (x0, y0), (x1, y1) = P(*a), P(*b)
    dxl, dyl = x1 - x0, y1 - y0; n = math.hypot(dxl, dyl)
    along = ((xx - x0) * dxl + (yy - y0) * dyl) / n
    dist = ((xx - x0) * dyl - (yy - y0) * dxl) / n + (fbm((3, 3), 91, 2) - 0.5) * L(5)
    core = 1 - smooth(0.75, 1.0, np.abs(dist) / L(wid))
    return core, along, dist / L(wid)
bands = np.zeros((H, W), np.float32); bdetail = bands.copy(); bstreak = bands.copy(); bround = bands.copy(); bshadow = bands.copy()
for a, b, wd in [((150, 395), (560, 615), 21), ((560, 395), (150, 615), 21), ((130, 560), (470, 745), 21), ((550, 560), (250, 745), 21)]:
    core, along, dn = band(a, b, wd)
    bands = np.maximum(bands, core)
    bround = np.maximum(bround, core * np.sqrt(np.clip(1 - dn ** 2, 0, 1)))
    shd = 1 - smooth(0.6, 1.4, np.abs(dn - 0.9) )
    bshadow = np.maximum(bshadow, shd * (1 - core))
    # compressed, twisted film: stretched texture along the strip + long shiny streaks
    tw2 = sample(along * 0.7, dn * L(wd) * 2.2, 0.0) * 1.3
    bdetail = np.where(core > bdetail * 0 + 0.01, np.maximum(bdetail, tw2 * core), bdetail)
    st = np.sin(dn * 5.0 + along / L(40) * 1.3 + 0.6 * fbm((3, 6), 99, 2))
    bstreak = np.maximum(bstreak, core * np.clip(st, 0, 1) ** 6)
    bstreak = np.maximum(bstreak, core * np.exp(-((np.abs(dn) - 0.9) / 0.08) ** 2))
bm = np.clip(blurf(sil, 6) * 1.3, 0, 1) * (1 - opening) * smooth(P(0, 330)[1], P(0, 360)[1], yy)
bands *= bm; bdetail *= bm; bstreak *= bm; bround *= bm; bshadow *= bm

# ---------- composite ----------
src = np.array(fg).astype(np.float32)
# how milky the film is: thicker at the edges of the hood (more layers, grazing view)
edge_dist = blurf(hood.astype(np.float32), 14)
body_in = blurf(sil, 40)
thick = 0.10 + 0.05 * layer + 0.22 * (1 - smooth(0.55, 0.98, body_in)) + 0.25 * (1 - smooth(0.5, 0.95, edge_dist))
rim = np.exp(-((fr - 1.075) / 0.05) ** 2) * hoodf                   # rolled edge around the face
thick = thick + 0.22 * rim + 0.18 * bands + 0.20 * headzone * (0.7 + 0.6 * layer)
thick = np.clip(thick, 0, 0.75) * np.maximum(wrapf, bands)
film = np.array([236, 238, 242], np.float32)
out = src * (1 - thick[..., None]) + film * thick[..., None]
# the real bubble detail: bright highlights + darker refractive rims
det = (detail * (1 - bands) + bdetail * 1.3) * np.maximum(wrapf, bands)
hi = np.clip(det, 0, None); lo = np.clip(-det, 0, None)
out = out + (255 - out) * np.clip(hi * 0.18 + np.clip(hi - 1.6, 0, None) ** 1.5 * 0.35, 0, 0.95)[..., None]
out = out * (1 - np.clip(lo * 0.06, 0, 0.25))[..., None]
rimL = (1 - smooth(0.35, 0.85, edge_dist)) * hoodf * (0.35 + 0.65 * np.clip((P(366, 0)[0] - xx) / L(220), 0, 1))
sheen = np.exp(-(((xx - P(250, 0)[0]) + 0.35 * (yy - P(0, 450)[1])) / L(22)) ** 2) * wrapf * 0.22 * smooth(P(0,330)[1], P(0,400)[1], yy)
out = out + (255 - out) * np.clip(bstreak * 0.55 + rim * 0.25 + rimL * 0.45 + sheen, 0, 1)[..., None]
# strips: darker at their sides, bright core, and a soft shadow on the wrap below them
out = out * (1 - (0.22 * bands * (1 - bround)))[..., None]
out = out + (255 - out) * (0.20 * bround ** 3)[..., None]
out = out * (1 - 0.16 * blurf(np.clip(bshadow, 0, 1), 3))[..., None]
# soft shadow the hood casts onto the face just inside the opening
shad = smooth(0.86, 1.0, fr) * opening
out = out * (1 - 0.20 * shad)[..., None]
cl = np.exp(-((fr - 1.0) / 0.012) ** 2)
out = out * (1 - 0.30 * cl)[..., None]
lip = np.exp(-((fr - 1.03) / 0.018) ** 2) * hoodf
out = out + (255 - out) * (0.45 * lip)[..., None]
# faint contact shadow on the wall outside the hood (light from upper left)
hb = blurf(hood.astype(np.float32), 20); sh_ = np.zeros_like(hb); oy_, ox_ = int(L(10)), int(L(8)); sh_[oy_:, ox_:] = hb[:-oy_, :-ox_]
outside = (1 - hoodf) * sh_
out = out * (1 - 0.18 * outside)[..., None]

fe = np.clip(1 - np.abs(hoodf - 0.5) * 2, 0, 1) ** 2 * smooth(1.05, 1.15, fr)
out = out + (255 - out) * (fe * 0.45)[..., None]
res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((W0, H0), Image.LANCZOS)
a = np.array(res).astype(np.float32)
wf = np.array(Image.fromarray((np.maximum(wrapf, bands) * 255).astype(np.uint8)).resize((W0, H0), Image.BILINEAR)).astype(np.float32)[..., None] / 255
a += np.random.default_rng(9).normal(0, 1.0, (H0, W0, 1)) * wf
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(OUT)
print('done')
