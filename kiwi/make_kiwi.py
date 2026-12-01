import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
rng = np.random.default_rng(7)
OUT = sys.argv[1]

def noise(shape, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random((cells[0], cells[1])).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
    return np.array(im).astype(np.float32) / 255

def fbm(shape, base, seed, oct=4):
    acc = np.zeros(shape, np.float32); amp = 1; tot = 0
    for o in range(oct):
        c = (max(2, int(base[0] * 2 ** o)), max(2, int(base[1] * 2 ** o)))
        acc += amp * noise(shape, c, seed + o); tot += amp; amp *= 0.5
    return acc / tot

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

# ---------- background ----------
bg = np.ones((H, W, 3), np.float32) * 255
grad = (yy / H)[..., None]
bg = bg * (1 - 0.07 * grad)
img = bg.copy()

# ---------- kiwi geometry ----------
cx, cy, a, b = 540.0, 950.0, 455.0, 365.0          # cut face
bcx, bcy, ba, bb = 540.0, 1035.0, 466.0, 415.0      # skin body
u = (xx - cx) / a; v = (yy - cy) / b
r = np.sqrt(u ** 2 + v ** 2); ang = np.arctan2(v, u)
face = r <= 1.0
bu = (xx - bcx) / ba; bv = (yy - bcy) / bb
br = np.sqrt(bu ** 2 + bv ** 2)
body = br <= 1.0
sil = face | body

# shadow
sh = Image.new('L', (W, H), 0)
ImageDraw.Draw(sh).ellipse((90, 1390, 990, 1500), fill=150)
sh = np.array(sh.filter(ImageFilter.GaussianBlur(35))).astype(np.float32) / 255
img = img * (1 - 0.35 * sh[..., None])

# skin
fz = fbm((H, W), (60, 34), 11, 3)
skin_base = np.array([118, 84, 46], np.float32)
shade = np.clip(1.15 - 0.55 * np.clip((bv + 0.2), 0, 1.2), 0.45, 1.2)
rim_dark = np.clip(1 - 0.5 * np.clip((br - 0.8) / 0.2, 0, 1), 0.4, 1)
skin = skin_base * (0.8 + 0.45 * fz)[..., None] * (shade * rim_dark)[..., None]
img[body] = skin[body]

# flesh
ray = np.interp((ang + math.pi) / (2 * math.pi) * 720, np.arange(721),
                np.convolve(rng.random(721), np.ones(3) / 3, 'same'))
ray2 = np.interp((ang + math.pi) / (2 * math.pi) * 2400, np.arange(2401), rng.random(2401))
outer = np.array([96, 160, 30], np.float32)
inner = np.array([170, 205, 70], np.float32)
t = np.clip((r - 0.35) / 0.6, 0, 1)[..., None]
flesh = inner * (1 - t) + outer * t
streak = 0.88 + 0.22 * ray + 0.08 * ray2
flesh = flesh * streak[..., None]
# pale radiating lines between seeds
lines = np.clip((ray2 - 0.93) / 0.07, 0, 1) * np.clip((0.75 - r) / 0.4, 0, 1)
flesh = flesh * (1 - lines[..., None] * 0.5) + np.array([225, 235, 170]) * lines[..., None] * 0.5
# core (slightly elongated)
cr = np.sqrt((u / 1.15) ** 2 + (v / 0.9) ** 2)
core_t = np.clip((0.30 - cr) / 0.05, 0, 1)[..., None]
core_col = np.array([232, 234, 185], np.float32) * (0.95 + 0.08 * fbm((H, W), (40, 40), 3, 2))[..., None]
flesh = flesh * (1 - core_t) + core_col * core_t
# edge: translucent lighter rim then thin skin line
edge_t = np.clip((r - 0.93) / 0.05, 0, 1)[..., None]
flesh = flesh * (1 - edge_t * 0.35) + np.array([185, 210, 110]) * edge_t * 0.35
skin_line = np.clip((r - 0.985) / 0.015, 0, 1)[..., None]
flesh = flesh * (1 - skin_line) + np.array([95, 75, 35]) * skin_line
# gentle light falloff + wet gloss
flesh = flesh * (1.04 - 0.12 * np.clip(v + 0.3, 0, 1.3))[..., None]
gloss = np.exp(-(((u + 0.35) / 0.35) ** 2 + ((v + 0.45) / 0.18) ** 2)) * 0.25
flesh = flesh + (255 - flesh) * gloss[..., None]
img[face] = flesh[face]

# seeds
seedl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(seedl)
for row, (rr, n, off) in enumerate([(0.36, 70, 0.0), (0.43, 74, 0.5), (0.50, 60, 0.25)]):
    for k in range(n):
        th = 2 * math.pi * (k + off + rng.uniform(-0.25, 0.25)) / n
        rad = rr + rng.uniform(-0.025, 0.025)
        if row == 2 and rng.random() < 0.45: continue
        px, py = cx + a * rad * math.cos(th), cy + b * rad * math.sin(th)
        dirx, diry = a * math.cos(th), b * math.sin(th); L = math.hypot(dirx, diry); dirx /= L; diry /= L
        ln, wd = rng.uniform(11, 16), rng.uniform(4, 5.5)
        pts = []
        for s in np.linspace(0, 2 * math.pi, 18):
            lx, ly = ln * math.cos(s) * (1 + 0.25 * math.cos(s)), wd * math.sin(s)
            pts.append((px + lx * dirx - ly * diry, py + lx * diry + ly * dirx))
        d.polygon(pts, fill=(22, 16, 10, 255))
        d.ellipse((px - dirx * 3 - 1.5, py - diry * 3 - 1.5, px - dirx * 3 + 1.5, py - diry * 3 + 1.5), fill=(120, 110, 90, 200))
sl = np.array(seedl.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32)
al = sl[..., 3:] / 255
img = img * (1 - al) + sl[..., :3] * al

# fuzz hairs on skin silhouette
fuzz = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(fuzz)
for k in range(2600):
    th = rng.uniform(0, 2 * math.pi)
    ex, ey = bcx + ba * math.cos(th), bcy + bb * math.sin(th)
    if (ex - cx) ** 2 / a ** 2 + (ey - cy) ** 2 / b ** 2 < 0.97: continue
    nx, ny = math.cos(th) / ba, math.sin(th) / bb; L = math.hypot(nx, ny); nx /= L; ny /= L
    ln = rng.uniform(3, 9); jit = rng.uniform(-0.6, 0.6)
    d.line((ex - nx * 2, ey - ny * 2, ex + (nx + jit * ny) * ln, ey + (ny - jit * nx) * ln),
           fill=(110, 80, 45, int(rng.uniform(90, 200))), width=1)
fl = np.array(fuzz).astype(np.float32); al = fl[..., 3:] / 255
img = img * (1 - al) + fl[..., :3] * al

# ---------- bubble wrap ----------
silim = Image.fromarray((sil * 255).astype(np.uint8))
dil = np.array(silim.filter(ImageFilter.GaussianBlur(22))).astype(np.float32) / 255
wob = fbm((H, W), (12, 7), 21, 3)
wrap = (dil > 0.06 + 0.12 * wob)
wrapf = np.array(Image.fromarray((wrap * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255

src = img.copy()
rot = math.radians(7)
X = (xx - 540) * math.cos(rot) + (yy - 930) * math.sin(rot)
Y = -(xx - 540) * math.sin(rot) + (yy - 930) * math.cos(rot)
s = 80.0; hs = s * math.sqrt(3) / 2
best = None
for ox, oy in [(0, 0), (s / 2, hs)]:
    i = np.round((X - ox) / s); j = np.round((Y - oy) / (2 * hs))
    ccx = i * s + ox; ccy = j * 2 * hs + oy
    dx, dy = X - ccx, Y - ccy; dd = dx * dx + dy * dy
    key = (i * 7.31 + j * 13.7 + ox).astype(np.float32)
    if best is None: best = [dd, dx, dy, key]
    else:
        m = dd < best[0]
        for idx, arr in enumerate([dd, dx, dy, key]): best[idx] = np.where(m, arr, best[idx])
dd, dx, dy, key = best
jit = (np.sin(key * 12.9898) * 43758.5453) % 1.0
R = 33.0 * (0.92 + 0.14 * jit)
t = np.sqrt(dd) / R
inb = (t < 1) & wrap
nz = np.sqrt(np.clip(1 - t ** 2, 0, 1))
# lens: sample magnified content (rotate offset back to image space)
mag = 0.78
sdx, sdy = dx * (mag - 1), dy * (mag - 1)
ix = sdx * math.cos(rot) - sdy * math.sin(rot); iy = sdx * math.sin(rot) + sdy * math.cos(rot)
sx = np.clip(xx + ix, 0, W - 1).astype(int); sy = np.clip(yy + iy, 0, H - 1).astype(int)
lens = src[sy, sx]
out = src.copy()
out[inb] = lens[inb] * 0.7 + src[inb] * 0.3
out = out + (255 - out) * (0.10 * nz * inb)[..., None]
nx, ny = dx / R, dy / R
# film haze everywhere in wrap
out = out + (255 - out) * (0.10 * wrapf)[..., None]
# bubble shading
rim = np.clip((t - 0.80) / 0.2, 0, 1) ** 2 * inb
darkring = np.exp(-((t - 0.985) / 0.02) ** 2) * wrap
spec = np.exp(-(((nx + 0.38 + 0.08 * (jit - 0.5)) / 0.15) ** 2 + ((ny + 0.40) / 0.11) ** 2)) * inb
broad = np.clip(-(nx + ny) * 0.7, 0, 1) * inb * 0.14
glint = np.exp(-((t - 0.72) / 0.06) ** 2) * np.clip((nx + ny) / 1.2, 0, 1) ** 3 * inb * 0.5
inner_shadow = np.clip((nx + ny), 0, 1) * nz * inb * 0.06
white_a = np.clip(rim * 0.38 + spec * 0.95 + broad + glint, 0, 1)
out = out * (1 - inner_shadow)[..., None]
out = out * (1 - darkring * 0.14)[..., None]
out = out + (255 - out) * white_a[..., None]
# film wrinkles
wn = fbm((H, W), (9, 5), 33, 4)
wr = np.exp(-((wn - 0.5) / 0.006) ** 2) * wrap * (1 - inb * 0.6)
out = out + (255 - out) * (wr * 0.15)[..., None]
# film edge highlight
edge = np.clip(1 - np.abs(wrapf - 0.5) * 2, 0, 1)
out = out * (1 - edge * 0.12)[..., None] + 255 * (edge * 0.12)[..., None]
img = src * (1 - wrapf[..., None]) + out * wrapf[..., None]

base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
base.save(OUT + '/kiwi_base.png')

# ---------- captions ----------
FONT = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
try: font = ImageFont.truetype(FONT, 72)
except OSError: font = ImageFont.truetype('/usr/share/fonts/truetype/freefont/FreeSansBold.ttf', 84)
emo_font = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
def emoji(ch, size):
    e = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(e).text((10, 10), ch, font=emo_font, embedded_color=True)
    e = e.crop(e.getbbox()); return e.resize((size, int(size * e.height / e.width)), Image.LANCZOS)

def txt(d, xy, s, anchor='la'):
    d.text(xy, s, font=font, fill='white', stroke_width=6, stroke_fill='black', anchor=anchor)

s1 = base.copy(); d = ImageDraw.Draw(s1)
txt(d, (540, 930), 'The perfect sound if', 'ms'); txt(d, (540, 1020), 'You had ADHD', 'ms')
s1.save(OUT + '/kiwi_1.png')

s2 = base.copy(); d = ImageDraw.Draw(s2)
lines = [('Pause: pop', 1), ('Share: BIG pop', 1), ('Comment: weird pop', 2), ('Follow: LOUD pop', 3)]
boom = emoji('\U0001F4A5', 60)
y = 790
for s_, n in lines:
    txt(d, (60, y), s_, 'ls')
    x = 60 + d.textlength(s_, font=font) + 18
    for k in range(n):
        s2.paste(boom, (int(x), y - 56), boom); x += 66
    y += 88
s2.save(OUT + '/kiwi_2.png')
print('done')
