import numpy as np, math, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
OUT = sys.argv[1]
rng = np.random.default_rng(5)

def noise(shape, cells, seed):
    r = np.random.default_rng(seed)
    g = r.random(cells).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
    return np.array(im).astype(np.float32) / 255

def fbm(shape, base, seed, oct=4):
    acc = np.zeros(shape, np.float32); amp = 1; tot = 0
    for o in range(oct):
        c = (max(2, int(base[0] * 2 ** o)), max(2, int(base[1] * 2 ** o)))
        acc += amp * noise(shape, c, seed + o); tot += amp; amp *= 0.5
    return acc / tot

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
img = np.ones((H, W, 3), np.float32) * 255 * (1 - 0.07 * (yy / H))[..., None]

# ---------- stick geometry (oblique view) ----------
P0 = np.array([60.0, 1250.0])          # front-bottom-left corner
e1 = np.array([730.0, -130.0])         # length (1000 units)
e2 = np.array([220.0, -170.0])         # depth  (250 units)
e3 = np.array([0.0, -215.0])           # height (250 units)
phys = {'e1': 1000.0, 'e2': 250.0, 'e3': 250.0}
faces = {
    'top':   (P0 + e3, e1, e2, 'e1', 'e2'),
    'front': (P0,      e1, e3, 'e1', 'e3'),
    'end':   (P0 + e1, e2, e3, 'e2', 'e3'),
}

def face_coords(origin, a, b):
    M = np.array([[a[0], b[0]], [a[1], b[1]]]); Mi = np.linalg.inv(M)
    px, py = xx - origin[0], yy - origin[1]
    s = Mi[0, 0] * px + Mi[0, 1] * py; t = Mi[1, 0] * px + Mi[1, 1] * py
    return s, t, M

# shadow
sh = Image.new('L', (W, H), 0)
ImageDraw.Draw(sh).polygon([tuple(P0 + (0, 10)), tuple(P0 + e1 + (0, 10)), tuple(P0 + e1 + e2 + (40, 25)), tuple(P0 + e2 + (40, 25))], fill=170)
sh = np.array(sh.filter(ImageFilter.GaussianBlur(28))).astype(np.float32) / 255
img *= (1 - 0.4 * sh[..., None])

tex = fbm((H, W), (50, 30), 4, 4)
fine = fbm((H, W), (240, 140), 9, 2)
masks = {}; coords = {}
butter = img.copy()
for name, (o, a, b, na, nb) in faces.items():
    s, t, M = face_coords(o, a, b)
    m = (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    masks[name] = m; coords[name] = (s, t, M, na, nb)
    if name == 'top':
        base = np.array([253, 230, 135], np.float32)
        shade = 1.0 - 0.06 * t + 0.03 * (1 - s)
        col = base * shade[..., None]
        streak = np.exp(-((t - 0.35 - 0.1 * s) / 0.10) ** 2) * 0.18
        col = col + (255 - col) * streak[..., None]
    elif name == 'front':
        base = np.array([246, 212, 100], np.float32)
        shade = 0.97 - 0.12 * t * 0 - 0.10 * (1 - t) + 0.05 * (1 - s)
        col = base * shade[..., None]
    else:
        base = np.array([234, 196, 88], np.float32)
        col = base * (0.95 - 0.05 * (1 - t))[..., None]
        # knife smear marks on cut end
        smear = fbm((H, W), (8, 60), 17, 3)
        col = col * (0.93 + 0.12 * smear)[..., None]
    col = col * (0.96 + 0.06 * tex + 0.03 * fine)[..., None]
    butter[m] = col[m]
sil = masks['top'] | masks['front'] | masks['end']
# soften / round the edges
edges = Image.new('L', (W, H), 0); d = ImageDraw.Draw(edges)
A, B, C, D = P0 + e3, P0 + e3 + e1, P0 + e3 + e1 + e2, P0 + e1
d.line([tuple(A), tuple(B)], fill=255, width=7)            # top-front edge
d.line([tuple(B), tuple(C)], fill=255, width=6)            # top-end edge
d.line([tuple(B), tuple(D)], fill=180, width=5)            # front-end edge
edges = np.array(edges.filter(ImageFilter.GaussianBlur(3))).astype(np.float32)[..., None] / 255
butter = butter * (1 - edges * 0.45) + np.array([255, 248, 210]) * edges * 0.45
silim = Image.fromarray((sil * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
sa = np.array(silim).astype(np.float32)[..., None] / 255
img = img * (1 - sa) + butter * sa

# ---------- bubble wrap ----------
dil = np.array(Image.fromarray((sil * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(20))).astype(np.float32) / 255
wob = fbm((H, W), (10, 6), 21, 3)
wrap = dil > 0.07 + 0.12 * wob
wrapf = np.array(Image.fromarray((wrap * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255

S, R0 = 96.0, 40.0
hs = S * math.sqrt(3) / 2

def hexnearest(X, Y):
    best = None
    for ox, oy in [(0, 0), (S / 2, hs)]:
        i = np.round((X - ox) / S); j = np.round((Y - oy) / (2 * hs))
        dx = X - (i * S + ox); dy = Y - (j * 2 * hs + oy); dd = dx * dx + dy * dy
        key = (i * 7.31 + j * 13.7 + ox).astype(np.float32)
        if best is None: best = [dd, dx, dy, key]
        else:
            m = dd < best[0]
            best = [np.where(m, n, o) for n, o in zip([dd, dx, dy, key], best)]
    return best

# per-pixel bubble params: physical offset (dx,dy), screen offset (sx,sy)
DX = np.zeros((H, W), np.float32); DY = DX.copy(); KEY = DX.copy(); SX = DX.copy(); SY = DX.copy()
assigned = np.zeros((H, W), bool)
for name in ['top', 'front', 'end']:
    s, t, M, na, nb = coords[name]
    X, Y = s * phys[na], t * phys[nb]
    if name == 'front': Y = phys[nb] - Y; flipy = -1
    else: flipy = 1
    dd, dx, dy, key = hexnearest(X + 13 * (name == 'end'), Y)
    m = masks[name]
    # screen offset of pixel from bubble centre
    sx = M[0, 0] * dx / phys[na] + M[0, 1] * flipy * dy / phys[nb]
    sy = M[1, 0] * dx / phys[na] + M[1, 1] * flipy * dy / phys[nb]
    DX[m], DY[m], KEY[m], SX[m], SY[m] = dx[m], dy[m], key[m] + 100 * len(name), sx[m], sy[m]
    assigned |= m
# margin around the stick: flat screen lattice
rest = wrap & ~assigned
dd, dx, dy, key = hexnearest(xx * 0.9, yy * 0.9)
DX[rest], DY[rest], KEY[rest], SX[rest], SY[rest] = dx[rest] / 0.9, dy[rest] / 0.9, key[rest], dx[rest] / 0.9, dy[rest] / 0.9

jit = (np.sin(KEY * 12.9898) * 43758.5453) % 1.0
R = R0 * (0.92 + 0.14 * jit)
t = np.sqrt(DX ** 2 + DY ** 2) / R
inb = (t < 1) & wrap
nz = np.sqrt(np.clip(1 - t ** 2, 0, 1))
src = img.copy()
mag = 0.8
lx = np.clip(xx + SX * (mag - 1), 0, W - 1).astype(int); ly = np.clip(yy + SY * (mag - 1), 0, H - 1).astype(int)
out = src.copy()
out[inb] = src[ly, lx][inb] * 0.75 + src[inb] * 0.25
out = out + (255 - out) * (0.09 * wrapf + 0.08 * nz * inb)[..., None]
# shading in screen-space direction
sr = np.sqrt(SX ** 2 + SY ** 2) + 1e-6
nx = SX / sr * t; ny = SY / sr * t
rim = np.clip((t - 0.80) / 0.2, 0, 1) ** 2 * inb
darkring = np.exp(-((t - 0.985) / 0.025) ** 2) * wrap
spec = np.exp(-(((nx + 0.38 + 0.08 * (jit - 0.5)) / 0.16) ** 2 + ((ny + 0.40) / 0.12) ** 2)) * inb
broad = np.clip(-(nx + ny) * 0.7, 0, 1) * inb * 0.13
glint = np.exp(-((t - 0.72) / 0.07) ** 2) * np.clip((nx + ny) / 1.2, 0, 1) ** 3 * inb * 0.5
out = out * (1 - (np.clip(nx + ny, 0, 1) * nz * inb * 0.07))[..., None]
ts = np.sqrt((SX - 0.16 * R) ** 2 + (SY - 0.22 * R) ** 2) / R
out = out * (1 - 0.16 * np.clip(1.0 - ts, 0, 1) ** 0.5 * (t > 0.93) * wrap)[..., None]
out = out * (1 - darkring * 0.30)[..., None]
out = out + (255 - out) * np.clip(rim * 0.5 + spec * 0.95 + broad + glint, 0, 1)[..., None]
wn = fbm((H, W), (9, 5), 33, 4)
wr = np.exp(-((wn - 0.5) / 0.006) ** 2) * wrap * (1 - inb * 0.6)
out = out + (255 - out) * (wr * 0.06)[..., None]
edge = np.clip(1 - np.abs(wrapf - 0.5) * 2, 0, 1)
out = out * (1 - edge * 0.15)[..., None] + 255 * (edge * 0.15)[..., None]
img = src * (1 - wrapf[..., None]) + out * wrapf[..., None]
base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

# ---------- captions ----------
font = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 72)
emo_font = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
def emoji(ch, size):
    e = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(e).text((10, 10), ch, font=emo_font, embedded_color=True)
    e = e.crop(e.getbbox()); return e.resize((size, int(size * e.height / e.width)), Image.LANCZOS)
def txt(d, xy, s, anchor='la'):
    d.text(xy, s, font=font, fill='white', stroke_width=6, stroke_fill='black', anchor=anchor)

s1 = base.copy(); d = ImageDraw.Draw(s1)
txt(d, (540, 985), 'The perfect sound if', 'ms'); txt(d, (540, 1075), 'You had ADHD', 'ms')
s1.save(OUT + '/butter_1.png')
s2 = base.copy(); d = ImageDraw.Draw(s2)
boom = emoji('\U0001F4A5', 60); y = 900
for s_, n in [('Pause: pop', 1), ('Share: BIG pop', 1), ('Comment: weird pop', 2), ('Follow: LOUD pop', 3)]:
    txt(d, (60, y), s_, 'ls'); x = 60 + d.textlength(s_, font=font) + 18
    for k in range(n): s2.paste(boom, (int(x), y - 56), boom); x += 66
    y += 88
s2.save(OUT + '/butter_2.png')
print('done')
