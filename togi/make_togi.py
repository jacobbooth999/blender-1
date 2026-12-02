import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
im = Image.open(SRC).convert('RGB')                     # 480x360 with letterbox bars
X0, X1, Y0, Y1 = 50, 430, 45, 315                        # crop (1x coords)
crop = im.crop((X0, Y0, X1, Y1))
SC = 1080 / (X1 - X0)
fw, fh = 1080, round((Y1 - Y0) * SC)
fg = crop.resize((fw, fh), Image.LANCZOS)

# outline of the person, traced on the 2x grid (960x720)
poly2x = [(120, 640), (130, 540), (160, 480), (185, 470), (190, 400), (205, 340), (180, 300), (168, 240),
          (180, 188), (230, 178), (290, 183), (340, 198), (350, 235), (350, 160), (380, 103), (450, 86),
          (530, 90), (585, 118), (597, 185), (590, 280), (566, 340), (575, 385), (600, 418), (612, 418),
          (615, 330), (600, 300), (603, 200), (612, 168), (680, 152), (742, 168), (772, 228), (772, 268),
          (738, 318), (748, 350), (748, 440), (738, 452), (762, 505), (797, 545), (805, 640)]
poly = [((x / 2 - X0) * SC, (y / 2 - Y0) * SC) for x, y in poly2x]
m = Image.new('L', (fw, fh), 0); ImageDraw.Draw(m).polygon(poly, fill=255)
sil = np.array(m) > 0

H, W = fh, fw
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def noise(cells, seed):
    g = np.random.default_rng(seed).random(cells).astype(np.float32)
    return np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
def fbm(base, seed, oct=4):
    acc = 0; amp = 1; tot = 0
    for o in range(oct):
        acc = acc + amp * noise((max(2, int(base[0] * 2 ** o)), max(2, int(base[1] * 2 ** o))), seed + o); tot += amp; amp *= .5
    return acc / tot

dil = np.array(m.filter(ImageFilter.GaussianBlur(14))).astype(np.float32) / 255
wrap = dil > 0.10 + 0.18 * fbm((8, 12), 21, 3)
wrapf = np.array(Image.fromarray((wrap * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255

src = np.array(fg).astype(np.float32)
S, R0 = 62.0, 26.0; hs = S * math.sqrt(3) / 2
rot = math.radians(6)
X = xx * math.cos(rot) + yy * math.sin(rot); Y = -xx * math.sin(rot) + yy * math.cos(rot)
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
R = R0 * (0.92 + 0.14 * jit)
t = np.sqrt(dd) / R; inb = (t < 1) & wrap
nz = np.sqrt(np.clip(1 - t ** 2, 0, 1))
mag = 0.8
sdx, sdy = dx * (mag - 1), dy * (mag - 1)
ix = sdx * math.cos(rot) - sdy * math.sin(rot); iy = sdx * math.sin(rot) + sdy * math.cos(rot)
lx = np.clip(xx + ix, 0, W - 1).astype(int); ly = np.clip(yy + iy, 0, H - 1).astype(int)
out = src.copy()
out[inb] = src[ly, lx][inb] * 0.75 + src[inb] * 0.25
out = out + (255 - out) * (0.12 * wrapf + 0.08 * nz * inb)[..., None]
nx, ny = dx / R, dy / R
rim = np.clip((t - 0.80) / 0.2, 0, 1) ** 2 * inb
darkring = np.exp(-((t - 0.985) / 0.025) ** 2) * wrap
spec = np.exp(-(((nx + 0.38 + 0.08 * (jit - 0.5)) / 0.16) ** 2 + ((ny + 0.40) / 0.12) ** 2)) * inb
broad = np.clip(-(nx + ny) * 0.7, 0, 1) * inb * 0.13
glint = np.exp(-((t - 0.72) / 0.07) ** 2) * np.clip((nx + ny) / 1.2, 0, 1) ** 3 * inb * 0.5
ts = np.sqrt((dx - 0.16 * R) ** 2 + (dy - 0.22 * R) ** 2) / R
out = out * (1 - 0.14 * np.clip(1 - ts, 0, 1) ** 0.5 * (t > 0.93) * wrap)[..., None]
out = out * (1 - darkring * 0.25)[..., None]
out = out + (255 - out) * np.clip(rim * 0.45 + spec * 0.95 + broad + glint, 0, 1)[..., None]
edge = np.clip(1 - np.abs(wrapf - 0.5) * 2, 0, 1)
out = out * (1 - edge * 0.3)[..., None] + 255 * (edge * 0.3)[..., None]
res = src * (1 - wrapf[..., None]) + out * wrapf[..., None]
fgw = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8))

# vertical 1080x1920 canvas: blurred fill behind the photo
CW, CH = 1080, 1920
bgs = CH / crop.height
bg = crop.resize((round(crop.width * bgs), CH), Image.LANCZOS)
l = (bg.width - CW) // 2; bg = bg.crop((l, 0, l + CW, CH)).filter(ImageFilter.GaussianBlur(40))
bg = Image.fromarray((np.array(bg).astype(np.float32) * 0.6).astype(np.uint8))
y = (CH - fh) // 2
bg.paste(fgw, (0, y))
bg.save(OUT)
print('done', fw, fh)
