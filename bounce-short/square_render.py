"""Renderer for the square real-physics short (reuses the sphere sprites from render.py)."""
import sys, math, subprocess
import numpy as np, cv2
from numba import njit
from PIL import Image, ImageDraw, ImageFont
import square as SQ
from render import draw_balls, palette, smooth_bump

W0, H0, SS = 1080, 1920, 2
import os
SQG = None
if os.environ.get("PROFILE") == "sqgrid":
    import sqgrid as SQG
    FRAMES = None
    NFRAMES = SQG.NFRAMES
    DUR = SQG.DURATION
    BR_, SP_ = SQG.BR, SQG.SP
else:
    FRAMES, IT, II, IV, IK = SQ.load()
    NFRAMES = SQ.NFRAMES
    DUR = SQ.DURATION
    BR_, SP_ = SQ.BR, SQ.SP


def camera(t):
    ph = 2 * math.pi * t / DUR
    az = math.radians(35 + 10 * math.sin(ph))
    el = math.radians(40 + 2 * math.sin(2 * ph))
    dist = 7.4
    tgt = np.array([0.0, 0.55, 0.0])
    pos = tgt + dist * np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)])
    fwd = tgt - pos; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return pos, right, up, fwd


@njit(cache=True, fastmath=True)
def surf_y(x, z, b, a1, a2, lm):
    return (b + a1 * math.cos(math.pi * x / lm) * math.cos(math.pi * z / lm)
            + a2 * math.cos(2 * math.pi * x / lm) * math.cos(2 * math.pi * z / lm))


@njit(cache=True, fastmath=True)
def background_square(img, kind, gw, pos, right, up, fwd, f, cx, cy, A, AIN, ybase, yrim, a1, a2, lm, sp, glow):
    H, W = kind.shape
    ox, oy, oz = pos[0], pos[1], pos[2]
    for py in range(H):
        for px in range(W):
            aa = (px - cx) / f; bb = -(py - cy) / f
            dx = fwd[0] + aa * right[0] + bb * up[0]
            dy = fwd[1] + aa * right[1] + bb * up[1]
            dz = fwd[2] + aa * right[2] + bb * up[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            best = 1e30; what = 0; nx = 0.0; ny = 1.0; nz = 0.0; hx = 0.0; hz = 0.0
            if dy < 0:
                # rim top
                t = (yrim - oy) / dy
                x = ox + t * dx; z = oz + t * dz
                m = max(abs(x), abs(z))
                if m < A and m > AIN and t < best:
                    best = t; what = 4; nx, ny, nz = 0.0, 1.0, 0.0; hx = x; hz = z
                # deformed plate surface (fixed-point iteration on the height field)
                ys = ybase
                for _ in range(5):
                    t = (ys - oy) / dy
                    x = ox + t * dx; z = oz + t * dz
                    ys = surf_y(x, z, ybase, a1, a2, lm)
                if abs(x) < AIN and abs(z) < AIN and t < best:
                    best = t; what = 2; hx = x; hz = z
                    e_ = 1e-3
                    gx = (surf_y(x + e_, z, ybase, a1, a2, lm) - surf_y(x - e_, z, ybase, a1, a2, lm)) / (2 * e_)
                    gz = (surf_y(x, z + e_, ybase, a1, a2, lm) - surf_y(x, z - e_, ybase, a1, a2, lm)) / (2 * e_)
                    nl = math.sqrt(gx * gx + 1 + gz * gz); nx, ny, nz = -gx / nl, 1 / nl, -gz / nl
            # inner rim walls (facing the centre)
            for ax in range(2):
                for sg in (-1.0, 1.0):
                    d_ = dx if ax == 0 else dz
                    o_ = ox if ax == 0 else oz
                    if abs(d_) < 1e-9: continue
                    t = (sg * AIN - o_) / d_
                    if t <= 0 or t >= best: continue
                    y = oy + t * dy
                    oth = (oz + t * dz) if ax == 0 else (ox + t * dx)
                    if ybase - 0.25 < y < yrim and abs(oth) < AIN:
                        if (d_ > 0) == (sg > 0):
                            best = t; what = 5; hx = ox + t * dx; hz = oz + t * dz
                            nx, ny, nz = (-sg, 0.0, 0.0) if ax == 0 else (0.0, 0.0, -sg)
            # outer sides of the plate block
            enter = -1e30; ext = 1e30; snx = 0.0; snz = 0.0; okk = True
            for ax in range(2):
                d_ = dx if ax == 0 else dz
                o_ = ox if ax == 0 else oz
                if abs(d_) < 1e-9:
                    if abs(o_) > A: okk = False
                    continue
                t1 = (-A - o_) / d_; t2 = (A - o_) / d_
                tn = min(t1, t2); tf = max(t1, t2)
                if tn > enter:
                    enter = tn; sg2 = -1.0 if d_ > 0 else 1.0
                    snx, snz = (sg2, 0.0) if ax == 0 else (0.0, sg2)
                ext = min(ext, tf)
            if okk and enter < ext and enter > 0 and enter < best:
                y = oy + enter * dy
                if 0 <= y <= yrim:
                    best = enter; what = 3; nx, ny, nz = snx, 0.0, snz; hx = ox + enter * dx; hz = y
            r = 0.0; g = 0.0; bl = 0.0; k = 0; w = 0.0
            if what == 2:
                k = 2
                gl = (abs(hx) / sp + 0.5) % 1.0; gl2 = (abs(hz) / sp + 0.5) % 1.0
                line = max(math.exp(-((gl - 0.5) ** 2) / 0.004), math.exp(-((gl2 - 0.5) ** 2) / 0.004))
                lam = max(0.0, nx * -0.45 + ny * 0.8 + nz * 0.4)
                v = 0.05 + 0.05 * lam - 0.012 * line
                rx_, ry_, rz_ = dx - 2 * (dx * nx + dy * ny + dz * nz) * nx, dy - 2 * (dx * nx + dy * ny + dz * nz) * ny, dz - 2 * (dx * nx + dy * ny + dz * nz) * nz
                v += 0.05 * max(0.0, rx_ * -0.35 + ry_ * 0.75 + rz_ * -0.55) ** 8
                # vibration energy glow (shows where the plate is bending)
                amp = abs(surf_y(hx, hz, 0.0, a1, a2, lm))
                gg = glow * min(1.0, amp / 0.12)
                r = v + gg * 0.9; g = v + gg * 0.2; bl = v * 1.08 + gg * 0.75
            elif what == 4 or what == 5:
                k = 3
                lam = max(0.0, nx * -0.5 + ny * 0.8 + nz * 0.5)
                v = 0.06 + 0.10 * lam
                r = v; g = v; bl = v * 1.08
            elif what == 3:
                k = 3
                lam = max(0.0, -0.6 * nx + 0.8 * nz)
                v = (0.018 + 0.06 * lam) * (0.55 + 0.45 * hz / yrim)
                r = v; g = v; bl = v * 1.1
            elif dy < 0:
                t = -oy / dy
                x = ox + t * dx; z = oz + t * dz
                rr = math.sqrt(x * x + z * z)
                k = 1
                spot = math.exp(-(rr * rr) / (2 * (A * 1.3) ** 2))
                v = 0.004 + 0.022 * spot
                r = v; g = v; bl = v * 1.15
                w = 0.5 * math.exp(-max(0.0, max(abs(x), abs(z)) - A) / 1.8)
            else:
                v = 0.006
                r = v; g = v; bl = v * 1.2
            img[py, px, 0] = r; img[py, px, 1] = g; img[py, px, 2] = bl
            kind[py, px] = k; gw[py, px] = w


def render(fr, scale=1.0):
    t = fr / SQ.FPS
    W = int(W0 * scale) * SS; H = int(H0 * scale) * SS
    f = 1950.0 * scale * SS; cx, cy = W / 2, H / 2
    pos, right, up, fwd = camera(t)
    if SQG is not None:
        b, a1, a2 = SQG.plate_offset(t), 0.0, 0.0
        ybase = SQ.Y0 + b
        h, _ = SQG.heights(t)
        P = np.stack([SQG.X, ybase + BR_ + h, SQG.Z], 1)
    else:
        b, a1, a2 = SQ.plate_state(t)
        ybase = SQ.Y0 + b
        P = FRAMES[min(fr, len(FRAMES) - 1)].copy()
    hrel = P[:, 1] - (ybase + BR_)
    col = palette(np.clip(hrel / 1.6, 0, 1) ** 0.85).astype(np.float64)
    if SQG is not None:
        fin = SQG.CYCLES[-1]; tl = t - (fin["t0"] + fin["tmax"])
        if tl >= 0:
            fl = math.exp(-tl * 3.2); col = col * (1 + 0.7 * fl) + 0.3 * fl
    img = np.zeros((H, W, 3), np.float32)
    kind = np.zeros((H, W), np.uint8); gw = np.zeros((H, W), np.float32)
    glow = 0.35 * (abs(a1) / 0.16 + abs(a2) / 0.17)
    background_square(img, kind, gw, pos, right, up, fwd, f, cx, cy, SQ.PLATE_A, SQ.A_IN, ybase,
                      ybase + SQ.RIM_H, a1, a2, SQ.LM, SP_, glow)
    L = np.array([-0.45, 0.62, 0.64]); L /= np.linalg.norm(L)

    def proj(Q):
        v = Q - pos
        zc = v @ fwd
        return cx + f * (v @ right) / zc, cy - f * (v @ up) / zc, zc
    bpx = f * BR_ / np.linalg.norm(pos)
    # ground mirror
    Q = P.copy(); Q[:, 1] = -Q[:, 1]
    sx, sy, zc = proj(Q)
    refl = np.zeros_like(img)
    draw_balls(refl, sx, sy, f * BR_ / zc, col, np.argsort(-zc), 1.0, L[0], -L[1], L[2])
    refl = cv2.GaussianBlur(refl, (0, 0), max(1.0, 0.36 * bpx))
    img += refl * ((kind == 1) * gw)[..., None]
    # glossy plate
    Q = P.copy(); Q[:, 1] = 2 * ybase - Q[:, 1]
    sx, sy, zc = proj(Q)
    gl = np.zeros_like(img)
    draw_balls(gl, sx, sy, f * BR_ / zc, col, np.argsort(-zc), 1.0, L[0], -L[1], L[2])
    gl = cv2.GaussianBlur(gl, (0, 0), max(2.0, 0.72 * bpx))
    img += gl * (kind == 2)[..., None] * 0.28
    # balls
    sx, sy, zc = proj(P)
    draw_balls(img, sx, sy, f * BR_ / zc, col, np.argsort(-zc), 1.0, L[0], L[1], L[2])
    img = cv2.resize(img, (W // SS, H // SS), interpolation=cv2.INTER_AREA)
    h2, w2 = img.shape[:2]
    small = cv2.resize(img, (w2 // 4, h2 // 4), interpolation=cv2.INTER_AREA)
    br = np.maximum(small - 0.5, 0)
    bloom = cv2.GaussianBlur(br, (0, 0), 3 * scale) * 0.7 + cv2.GaussianBlur(br, (0, 0), 14 * scale) * 0.8
    img += cv2.resize(bloom, (w2, h2))
    knee = 0.75
    img = np.where(img < knee, img, knee + (1 - knee) * np.tanh((img - knee) / (1 - knee)))
    yy, xx = np.mgrid[0:h2, 0:w2].astype(np.float32)
    img *= (1 - 0.35 * (((xx / w2 - 0.5) * 1.2) ** 2 + (yy / h2 - 0.5) ** 2))[..., None]
    out = np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)
    # caption
    pil = Image.fromarray(out); d = ImageDraw.Draw(pil)
    sc = w2 / 1080
    fnt = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", int(38 * sc))
    if SQG is None:
        msg = "REAL PHYSICS SIMULATION"
        tw = d.textlength(msg, font=fnt)
        d.text(((w2 - tw) / 2, 150 * sc), msg, font=fnt, fill=(235, 235, 245))
    return np.array(pil)[..., ::-1].copy()


if __name__ == "__main__":
    if sys.argv[1] == "still":
        sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        cv2.imwrite(sys.argv[3], render(int(sys.argv[2]), sc))
    else:
        a, b_, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        w, h = W0, H0
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                              "-r", str(SQ.FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "15",
                              "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fr in range(a, b_):
            p.stdin.write(render(fr).tobytes())
        p.stdin.close(); p.wait()
