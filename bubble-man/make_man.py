import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]
K = 2.0
fg = Image.open(SRC).convert('RGB')
fg = fg.resize((int(fg.width * K), int(fg.height * K)), Image.LANCZOS)
W, H = fg.size
P = lambda x, y: (x * K, y * K)
L = lambda r: r * K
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
smooth = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0), 0, 1))

# ---- wrap area: silhouette grown outward with loose, irregular film edges ----
dil = blurf(np.array(m) / 255.0, 34)
wrap = dil > 0.05 + 0.22 * fbm((6, 9), 21, 4)
wrapf = blurf(wrap.astype(np.float32), 1.0)

# ---- bubble lattice that curves around head, fists and torso ----
LX, LY = xx.copy(), yy.copy()
for (cx, cy), rx, ry in [(P(468, 430), L(285), L(370))]:
    u, v = (xx - cx) / rx, (yy - cy) / ry; r = np.sqrt(u * u + v * v) + 1e-6
    rr = np.minimum(r, 0.985)
    k = (np.arcsin(rr) / rr - 1) * 0.55                                   # stretch lattice near the rim
    wgt = 1 - smooth(0.8, 1.35, r)
    LX += wgt * k * (xx - cx); LY += wgt * k * (yy - cy)
cx, rx = P(450, 0)[0], L(470)                                      # torso: cylinder (x only)
u = np.clip((xx - cx) / rx, -0.985, 0.985)
tw = smooth(P(0, 760)[1], P(0, 820)[1], yy)
LX += tw * (np.arcsin(u) * rx - (xx - cx))
LX += 6 * (fbm((4, 6), 5, 2) - 0.5) * 2; LY += 6 * (fbm((4, 6), 6, 2) - 0.5) * 2

S, R0 = 112.0, 48.0; hs = S * math.sqrt(3) / 2
rot = math.radians(6)
X = LX * math.cos(rot) + LY * math.sin(rot); Y = -LX * math.sin(rot) + LY * math.cos(rot)
best = None
for ox, oy in [(0, 0), (S / 2, hs)]:
    i = np.round((X - ox) / S); j = np.round((Y - oy) / (2 * hs))
    dx = X - (i * S + ox); dy = Y - (j * 2 * hs + oy); dd = dx * dx + dy * dy
    key = (i * 7.31 + j * 13.7 + ox).astype(np.float32)
    if best is None: best = [dd, dx, dy, key]
    else:
        mm = dd < best[0]; best = [np.where(mm, n, o) for n, o in zip([dd, dx, dy, key], best)]
dd, dx, dy, key = best
jit = (np.sin(key * 12.9898) * 43758.5453) % 1.0
R = R0 * (0.9 + 0.18 * jit)
t = np.sqrt(dd) / R

# ---- creases / folds in the film ----
def foldline(a, b, wid, wob):
    (x0, y0), (x1, y1) = P(*a), P(*b)
    dxl, dyl = x1 - x0, y1 - y0; n = math.hypot(dxl, dyl)
    along = ((xx - x0) * dxl + (yy - y0) * dyl) / n
    dist = ((xx - x0) * dyl - (yy - y0) * dxl) / n + wob
    fade = np.clip(along / (0.15 * n), 0, 1) * np.clip((n - along) / (0.15 * n), 0, 1)
    return np.exp(-(dist / wid) ** 2) * fade
wobn = (fbm((3, 3), 41, 2) - 0.5) * 2 * L(10)
crease = np.zeros((H, W), np.float32); creasew = crease.copy(); crease2 = crease.copy()
for a, b in [((170, 215), (770, 140)), ((215, 590), (330, 900)), ((720, 600), (590, 900)), ((0, 815), (900, 770)), ((560, 70), (760, 520))]:
    crease += foldline(a, b, L(1.6), wobn)
    creasew += foldline(a, b, L(9), wobn)
    crease2 += foldline(a, b, L(1.2), wobn + L(9)) * 0.5
crease = np.clip(crease, 0, 1) * wrap; creasew = np.clip(creasew, 0, 1) * wrap; crease2 = np.clip(crease2, 0, 1) * wrap
# ---- packing tape strips ----
tape = Image.new('L', (W, H), 0); td = ImageDraw.Draw(tape)
def strip(a, b, wdt):
    (x0, y0), (x1, y1) = P(*a), P(*b); w = L(wdt) / 2
    nx, ny = -(y1 - y0), (x1 - x0); n = math.hypot(nx, ny); nx, ny = nx / n * w, ny / n * w
    td.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], fill=255)
strip((0, 868), (900, 852), 46)
strip((185, 392), (750, 372), 40)
tapef = blurf(np.array(tape) / 255.0, 0.8) * wrapf
tape_edge = np.clip(1 - np.abs(tapef - 0.5) * 2, 0, 1)

flat = np.clip(creasew * 0.8 + tapef * 0.55, 0, 1)              # bubbles squashed under folds/tape
inb = (t < 1) & wrap
bub = inb * (1 - flat)
nz = np.sqrt(np.clip(1 - t ** 2, 0, 1))

src = np.array(fg).astype(np.float32)
mag = 0.8
lx = np.clip(xx + dx * (mag - 1), 0, W - 1).astype(int); ly = np.clip(yy + dy * (mag - 1), 0, H - 1).astype(int)
out = src.copy()
lensed = src[ly, lx] * 0.75 + src * 0.25
out = out * (1 - bub[..., None]) + lensed * bub[..., None]
# plastic haze: lower contrast, faint cool tint
haze = 0.16 * wrapf + 0.07 * nz * bub
out = out * (1 - haze[..., None]) + np.array([238, 242, 248]) * haze[..., None]

nx, ny = dx / R, dy / R
rim = np.clip((t - 0.80) / 0.2, 0, 1) ** 2 * bub
darkring = np.exp(-((t - 0.985) / 0.025) ** 2) * wrap * (1 - flat)
spec = np.exp(-(((nx + 0.38 + 0.08 * (jit - 0.5)) / 0.16) ** 2 + ((ny + 0.40) / 0.12) ** 2)) * bub
broad = np.clip(-(nx + ny) * 0.7, 0, 1) * bub * 0.12
glint = np.exp(-((t - 0.72) / 0.07) ** 2) * np.clip((nx + ny) / 1.2, 0, 1) ** 3 * bub * 0.5
ts = np.sqrt((dx - 0.16 * R) ** 2 + (dy - 0.22 * R) ** 2) / R
out *= (1 - 0.14 * np.clip(1 - ts, 0, 1) ** 0.5 * (t > 0.93) * wrap * (1 - flat))[..., None]
out *= (1 - darkring * 0.25)[..., None]
white = rim * 0.42 + spec * 0.95 + broad + glint
# glossy sheen streaks across the whole sheet
sh = fbm((3, 2), 63, 3)
white += np.exp(-((sh - 0.56) / 0.035) ** 2) * wrapf * 0.28 + np.exp(-((sh - 0.40) / 0.02) ** 2) * wrapf * 0.15
# creases: bright ridge with a shadow beside it
white += crease * 0.55 + crease2 * 0.4
shadow = np.roll(np.roll(crease, 7, 0), 5, 1) * 0.28 + np.roll(np.roll(crease2, 5, 0), 4, 1) * 0.18
out *= (1 - shadow[..., None])
# tape: slight warm tint, shine along its length, visible edges
out = out * (1 - tapef[..., None] * 0.22) + np.array([255, 244, 214]) * tapef[..., None] * 0.22
tsh = fbm((2, 10), 77, 2)
white += tapef * np.exp(-((tsh - 0.5) / 0.06) ** 2) * 0.4 + tape_edge * 0.55
out *= (1 - np.roll(tape_edge, 2, 0) * 0.3)[..., None]
# loose film edge: folded-over bright rim with a soft shadow inside
fe = np.clip(1 - np.abs(wrapf - 0.5) * 2, 0, 1)
fold = blurf((wrapf > 0.5) & ~(blurf(wrapf, 7) > 0.97), 3) * wrapf
white += fe * 0.5 + fold * 0.25
out = out + (255 - out) * np.clip(white, 0, 1)[..., None]
res = src * (1 - wrapf[..., None]) + out * wrapf[..., None]
fgw = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8))

fgw.save(OUT)
print('done')
