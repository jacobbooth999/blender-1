"""Ray-cast renderer for the soap short (numba). Boxes only: soap pieces + knife.

python3 render.py still <frame> out.png [scale]
python3 render.py chunk <a> <b> out.mp4 [scale]
"""
import sys, math, subprocess
import numpy as np, cv2
from numba import njit
from PIL import Image, ImageDraw, ImageFont
import timeline as TL

W0, H0 = 1080, 1920
SS = 2
LKEY = np.array([-0.55, 1.0, 0.5]); LKEY /= np.linalg.norm(LKEY)
LFILL = np.array([0.7, 0.45, 0.35]); LFILL /= np.linalg.norm(LFILL)
SHX0, SHX1, SHZ0, SHZ1, SHRES = -2.8, 1.8, -2.0, 1.3, 0.004
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def camera(t):
    # portrait framing: look down the bar's length, bar runs up the screen, slices pile toward the bottom
    az = math.radians(70 + 2.0 * math.sin(t * 0.21))
    el = math.radians(50 + 1.0 * math.sin(t * 0.17))
    dist = 2.15 - 0.04 * math.sin(t * 0.13)
    tgt = np.array([TL.camera_target_x(t), 0.07, 0.0])
    pos = tgt + dist * np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)])
    fwd = tgt - pos; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return pos, right, up, fwd


@njit(cache=True, fastmath=True)
def ray_box(ox, oy, oz, dx, dy, dz, lo, hi):
    """slab test -> (t_enter, axis, sign) ; t<0 = miss"""
    tn = -1e30; tf = 1e30; ax = -1; sg = 0.0
    o = (ox, oy, oz); d = (dx, dy, dz)
    for a in range(3):
        if abs(d[a]) < 1e-12:
            if o[a] < lo[a] or o[a] > hi[a]: return -1.0, -1, 0.0
            continue
        t1 = (lo[a] - o[a]) / d[a]; t2 = (hi[a] - o[a]) / d[a]
        s = -1.0
        if t1 > t2:
            t1, t2 = t2, t1; s = 1.0
        if t1 > tn:
            tn = t1; ax = a; sg = s
        if t2 < tf: tf = t2
    if tn <= tf and tn > 1e-5: return tn, ax, sg
    return -1.0, -1, 0.0


@njit(cache=True, fastmath=True)
def ray_obox(ox, oy, oz, dx, dy, dz, c, h, ct, st):
    """ray vs box rotated by theta about z: returns t, axis, sign (local), local hit point"""
    rx, ry, rz = ox - c[0], oy - c[1], oz - c[2]
    lox = rx * ct + ry * st; loy = -rx * st + ry * ct
    ldx = dx * ct + dy * st; ldy = -dx * st + dy * ct
    lo = (-h[0], -h[1], -h[2]); hi = (h[0], h[1], h[2])
    tt, ax, sg = ray_box(lox, loy, rz, ldx, ldy, dz, lo, hi)
    return tt, ax, sg, lox + tt * ldx, loy + tt * ldy, rz + tt * dz


@njit(cache=True, fastmath=True)
def hashn(x, y, z):
    v = math.sin(x * 12.9898 + y * 78.233 + z * 37.719) * 43758.5453
    return v - math.floor(v)


@njit(cache=True, fastmath=True)
def kernel(img, pos, right, up, fwd, f, cx, cy, cen, half, cth, sth, mat, ext, col, tile_start, tile_list, TS, ntx,
           bg, shadow, sh0x, sh0z, shres, Lk, Lf):
    H, W = img.shape[0], img.shape[1]
    nb = cen.shape[0]
    ox, oy, oz = pos[0], pos[1], pos[2]
    for py in range(H):
        for px in range(W):
            a = (px + 0.5 - cx) / f; b = -(py + 0.5 - cy) / f
            dx = fwd[0] + a * right[0] + b * up[0]
            dy = fwd[1] + a * right[1] + b * up[1]
            dz = fwd[2] + a * right[2] + b * up[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n
            tile = (py // TS) * ntx + (px // TS)
            best = 1e30; bi = -1; bax = 0; bsg = 0.0; lpx = 0.0; lpy = 0.0; lpz = 0.0
            for q in range(tile_start[tile], tile_start[tile + 1]):
                i = tile_list[q]
                tt, ax, sg, qx, qy, qz = ray_obox(ox, oy, oz, dx, dy, dz, cen[i], half[i], cth[i], sth[i])
                if tt > 0 and tt < best:
                    best = tt; bi = i; bax = ax; bsg = sg; lpx = qx; lpy = qy; lpz = qz
            r = 0.0; g = 0.0; bl = 0.0
            if bi >= 0:
                p0 = ox + best * dx; p1 = oy + best * dy; p2 = oz + best * dz
                lp = (lpx, lpy, lpz)
                hb = half[bi]
                ct = cth[bi]; st = sth[bi]
                nn = [0.0, 0.0, 0.0]; nn[bax] = bsg
                m = mat[bi]
                vx, vy, vz = -dx, -dy, -dz
                if m == 0:
                    face_ext = ext[bi, 2 * bax + (1 if bsg > 0 else 0)]
                    for ob in range(3):
                        if ob == bax: continue
                        dlo = lp[ob] + hb[ob]; dhi = hb[ob] - lp[ob]
                        wl = 0.016 if ext[bi, 2 * ob] else 0.0022
                        wh = 0.016 if ext[bi, 2 * ob + 1] else 0.0022
                        wl = min(wl, hb[ob] * 0.45); wh = min(wh, hb[ob] * 0.45)
                        if dlo < wl: nn[ob] -= 0.85 * (1 - dlo / wl)
                        if dhi < wh: nn[ob] += 0.85 * (1 - dhi / wh)
                    ln = math.sqrt(nn[0] ** 2 + nn[1] ** 2 + nn[2] ** 2)
                    l0, l1, l2 = nn[0] / ln, nn[1] / ln, nn[2] / ln
                    nx = l0 * ct - l1 * st; ny = l0 * st + l1 * ct; nz = l2   # back to world
                    ao = 1.0
                    if st == 0.0 and (bax != 1 or bsg < 0):
                        gap = 1.0
                        for j in range(nb):
                            if j == bi or mat[j] != 0 or sth[j] != 0.0: continue
                            ok = True
                            pw = (p0, p1, p2)
                            for ob in range(3):
                                if ob == bax: continue
                                if pw[ob] < cen[j, ob] - half[j, ob] - 0.004 or pw[ob] > cen[j, ob] + half[j, ob] + 0.004: ok = False
                            if not ok: continue
                            gg = (cen[j, bax] - half[j, bax] - pw[bax]) if bsg > 0 else (pw[bax] - cen[j, bax] - half[j, bax])
                            if gg > -1e-4 and gg < gap: gap = gg
                        ao = 1 - 0.6 * math.exp(-max(gap, 0.0) / 0.010)
                    if ny < 0.9:
                        ao *= 1 - 0.28 * math.exp(-p1 / 0.02)
                    shd = 1.0
                    for j in range(nb):
                        if mat[j] == 0 or mat[j] == 3: continue
                        ts, _, _, _, _, _ = ray_obox(p0 + nx * 1e-4, p1 + ny * 1e-4, p2 + nz * 1e-4, Lk[0], Lk[1], Lk[2], cen[j], half[j], cth[j], sth[j])
                        if ts > 0: shd = 0.55
                    ndl = nx * Lk[0] + ny * Lk[1] + nz * Lk[2]
                    dif = max(0.0, (ndl + 0.25) / 1.25)
                    fil = max(0.0, nx * Lf[0] + ny * Lf[1] + nz * Lf[2])
                    amb = 0.42 + 0.14 * ny
                    hx, hy, hz = Lk[0] + vx, Lk[1] + vy, Lk[2] + vz
                    hn = math.sqrt(hx * hx + hy * hy + hz * hz)
                    ndh = max(0.0, (nx * hx + ny * hy + nz * hz) / hn)
                    ndv = max(0.0, nx * vx + ny * vy + nz * vz)
                    if face_ext:
                        spec = 0.30 * ndh ** 70 + 0.06 * (1 - ndv) ** 4
                        tex = 1.0
                    else:
                        spec = 0.05 * ndh ** 10
                        tex = 1.04 + 0.05 * (hashn(math.floor(lpx / 0.0025), math.floor(lpy / 0.0025), math.floor(lpz / 0.0025)) - 0.5)
                    lit = (amb + 0.72 * dif * shd + 0.18 * fil) * ao
                    for c in range(3):
                        alb = col[bi, c] * tex
                        sss = 0.10 * math.sqrt(col[bi, c]) * (1 - ndv) ** 2
                        v = alb * lit + spec * shd + sss
                        if c == 0: r = v
                        elif c == 1: g = v
                        else: bl = v
                elif m == 1:
                    nx, ny, nz = nn[0], nn[1], nn[2]
                    dn = dx * nx + dy * ny + dz * nz
                    rx, ry, rz = dx - 2 * dn * nx, dy - 2 * dn * ny, dz - 2 * dn * nz
                    sb = rx * -0.45 + ry * 0.75 + rz * 0.48
                    soft = min(1.0, max(0.0, (sb - 0.80) / 0.12))
                    grad = 0.5 + 0.5 * math.sin((p1 * 3.0 + (p0 + p2) * 1.3) * 3.14159)
                    env = 0.62 + 0.22 * grad + 0.25 * max(0.0, ry) + 0.9 * soft
                    brush = 0.96 + 0.04 * math.sin((p0 + p2) * 900.0)
                    edge = 0.0
                    for ob in range(3):
                        if ob == bax: continue
                        dd = min(lp[ob] + hb[ob], hb[ob] - lp[ob])
                        if dd < 0.006: edge = max(edge, 1 - dd / 0.006)
                    for c in range(3):
                        v = (0.10 + 0.72 * env * brush) * (0.8 + 0.2 * bg[c]) + 0.45 * edge
                        if c == 0: r = v
                        elif c == 1: g = v
                        else: bl = v
                else:
                    nx, ny, nz = nn[0], nn[1], nn[2]
                    ndl = max(0.0, nx * Lk[0] + ny * Lk[1] + nz * Lk[2])
                    hx, hy, hz = Lk[0] - dx, Lk[1] - dy, Lk[2] - dz
                    hn = math.sqrt(hx * hx + hy * hy + hz * hz)
                    sp = 0.35 * max(0.0, (nx * hx + ny * hy + nz * hz) / hn) ** 40
                    v = 0.035 + 0.06 * ndl
                    r = v + sp; g = v * 0.95 + sp; bl = v * 0.9 + sp
            else:
                if dy < 0:
                    t = -oy / dy
                    gx = ox + t * dx; gz = oz + t * dz
                    sx = int((gx - sh0x) / shres); sz = int((gz - sh0z) / shres)
                    cast = 0.0; cont = 0.0
                    if sx >= 0 and sz >= 0 and sx < shadow.shape[1] and sz < shadow.shape[0]:
                        cast = shadow[sz, sx, 0]; cont = shadow[sz, sx, 1]
                    rr = math.sqrt((gx - pos[0] * 0.0 - sh0x - 1.8) ** 2 + gz * gz)
                    light = (1.0 - 0.10 * min(1.0, rr / 2.2) ** 2) * (1 - 0.30 * cast - 0.45 * cont)
                    r = bg[0] * light; g = bg[1] * light; bl = bg[2] * light
                else:
                    r = bg[0]; g = bg[1]; bl = bg[2]
            img[py, px, 0] = r; img[py, px, 1] = g; img[py, px, 2] = bl


@njit(cache=True)
def build_tiles(rects, H, W, TS):
    ntx = (W + TS - 1) // TS; nty = (H + TS - 1) // TS
    cnt = np.zeros(ntx * nty + 1, np.int64)
    for i in range(rects.shape[0]):
        x0 = max(0, int(rects[i, 0]) // TS); x1 = min(ntx - 1, int(rects[i, 1]) // TS)
        y0 = max(0, int(rects[i, 2]) // TS); y1 = min(nty - 1, int(rects[i, 3]) // TS)
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                cnt[ty * ntx + tx + 1] += 1
    start = np.cumsum(cnt)
    fill = start[:-1].copy()
    lst = np.zeros(start[-1], np.int64)
    for i in range(rects.shape[0]):
        x0 = max(0, int(rects[i, 0]) // TS); x1 = min(ntx - 1, int(rects[i, 1]) // TS)
        y0 = max(0, int(rects[i, 2]) // TS); y1 = min(nty - 1, int(rects[i, 3]) // TS)
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                k = ty * ntx + tx
                lst[fill[k]] = i; fill[k] += 1
    return start, lst, ntx


def corners(c, h, th):
    ct, st = math.cos(th), math.sin(th)
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                x, y, z = sx * h[0], sy * h[1], sz * h[2]
                out.append([c[0] + x * ct - y * st, c[1] + x * st + y * ct, c[2] + z])
    return np.array(out)


def scene(t):
    si = TL.seg_at(t)
    segs = [si]
    if si > 0 and t < TL.SEGMENTS[si - 1]["exit"] + TL.TRANS:
        segs.append(si - 1)
    CEN, HALF, THETA, MAT, EXT, COL = [], [], [], [], [], []
    for s in segs:
        c, h, th, ext = TL.boxes(s, t)
        CEN.append(c); HALF.append(h); THETA.append(th); EXT.append(ext)
        MAT.append(np.zeros(len(c), np.int64)); COL.append(np.tile(TL.SEGMENTS[s]["soap"], (len(c), 1)))
        k = TL.knife(s, t)
        if k is not None:
            lo, hi = k
            CEN.append((lo + hi) / 2); HALF.append((hi - lo) / 2); THETA.append(np.zeros(2))
            EXT.append(np.zeros((2, 6), bool)); MAT.append(np.array([1, 2])); COL.append(np.zeros((2, 3)))
    bg = np.array(TL.SEGMENTS[si]["bg"])
    if si > 0:
        a = TL.SEGMENTS[si - 1]["exit"]
        x = TL.ease((t - a) / TL.TRANS)
        bg = np.array(TL.SEGMENTS[si - 1]["bg"]) * (1 - x) + bg * x
    th = np.concatenate(THETA)
    return (np.concatenate(CEN), np.concatenate(HALF), th, np.concatenate(MAT), np.concatenate(EXT),
            np.concatenate(COL).astype(np.float64), bg, si)


def shadow_map(cen, half, theta, x0):
    nx = int((SHX1 - SHX0) / SHRES); nz = int((SHZ1 - SHZ0) / SHRES)
    cast = np.zeros((nz, nx), np.float32); cont = np.zeros((nz, nx), np.float32)
    sx, sz = -LKEY[0] / LKEY[1], -LKEY[2] / LKEY[1]
    for i in range(len(cen)):
        cs = corners(cen[i], half[i], theta[i])
        if cs[:, 1].min() > 1.2: continue
        if cs[:, 0].max() < x0 + SHX0 - 1 or cs[:, 0].min() > x0 + SHX1 + 1: continue
        px = (cs[:, 0] + sx * cs[:, 1] - x0 - SHX0) / SHRES
        pz = (cs[:, 2] + sz * cs[:, 1] - SHZ0) / SHRES
        hull = cv2.convexHull(np.stack([px, pz], 1).astype(np.float32)).astype(np.int32)
        cv2.fillConvexPoly(cast, hull, 1.0)
        low = cs[cs[:, 1] < 0.012]
        if len(low) >= 2:
            qx = (cs[:, 0] - x0 - SHX0) / SHRES; qz = (cs[:, 2] - SHZ0) / SHRES
            sel = cs[:, 1] < max(0.012, cs[:, 1].min() + 0.03)
            pts = np.stack([qx[sel], qz[sel]], 1).astype(np.float32)
            if len(pts) >= 3:
                cv2.fillConvexPoly(cont, cv2.convexHull(pts).astype(np.int32), 1.0)
    cast = cv2.GaussianBlur(cast, (0, 0), 7)
    cont = cv2.GaussianBlur(cont, (0, 0), 3.5)
    return np.stack([cast, cont], -1)


def text_overlay(img, t, si):
    s = TL.SEGMENTS[si]
    n_now = TL.chops_done(s, t)
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    Wd = img.shape[1]; sc = Wd / 1080
    ink = tuple(int(255 * v * 0.45) for v in s["soap"])
    a_in = 1.0
    if si > 0:
        a_in = TL.ease((t - TL.SEGMENTS[si - 1]["exit"] - 0.5) / 0.5)
    if "exit" in s:
        a_in *= 1 - TL.ease((t - s["exit"]) / 0.35)
    if a_in > 0.01:
        f1 = ImageFont.truetype(FONT_M, int(44 * sc))
        f2 = ImageFont.truetype(FONT_B, int(150 * sc))
        lab = f"{s['n']} chops"
        layer = Image.new("RGBA", pil.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
        w1 = dl.textlength(lab, font=f1)
        dl.text(((Wd - w1) / 2, 120 * sc), lab, font=f1, fill=ink + (int(200 * a_in),))
        num = f"{n_now}"
        w2 = dl.textlength(num, font=f2)
        dl.text(((Wd - w2) / 2, 172 * sc), num, font=f2, fill=ink + (int(255 * a_in),))
        pil = Image.alpha_composite(pil.convert("RGBA"), layer).convert("RGB")
    if si == len(TL.SEGMENTS) - 1:
        a = TL.ease((t - s["end"] - 0.6) / 0.5)
        if a > 0.01:
            layer = Image.new("RGBA", pil.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(layer)
            f3 = ImageFont.truetype(FONT_B, int(58 * sc))
            msg = "10, 50 or 100 chops?"
            w3 = dl.textlength(msg, font=f3)
            dl.text(((Wd - w3) / 2, 1540 * sc), msg, font=f3, fill=ink + (int(255 * a),))
            f4 = ImageFont.truetype(FONT_M, int(40 * sc))
            msg2 = "which was most satisfying?"
            w4 = dl.textlength(msg2, font=f4)
            dl.text(((Wd - w4) / 2, 1620 * sc), msg2, font=f4, fill=ink + (int(210 * a),))
            pil = Image.alpha_composite(pil.convert("RGBA"), layer).convert("RGB")
    return np.array(pil)


def render(t, scale=1.0):
    W = int(W0 * scale) * SS; H = int(H0 * scale) * SS
    f = 1650.0 * scale * SS; cx, cy = W / 2, H / 2
    pos, right, up, fwd = camera(t)
    cen, half, theta, mat, ext, col, bg, si = scene(t)
    cth = np.cos(theta); sth = np.sin(theta)
    sth[np.abs(theta) < 1e-12] = 0.0
    rects = np.zeros((len(cen), 4))
    for i in range(len(cen)):
        cs = corners(cen[i], half[i], theta[i]) - pos
        zc = cs @ fwd
        if (zc <= 0.01).all():
            rects[i] = [-10, -5, -10, -5]; continue
        if (zc <= 0.01).any():
            rects[i] = [0, W, 0, H]; continue
        sx = cx + f * (cs @ right) / zc; sy = cy - f * (cs @ up) / zc
        rects[i] = [sx.min() - 2, sx.max() + 2, sy.min() - 2, sy.max() + 2]
    keep = (rects[:, 1] >= 0) & (rects[:, 0] <= W) & (rects[:, 3] >= 0) & (rects[:, 2] <= H)
    keep |= mat != 0
    x0 = TL.camera_target_x(t)
    sh = shadow_map(cen, half, theta, x0)
    cen, half, cth, sth, mat, ext, col, rects = cen[keep], half[keep], cth[keep], sth[keep], mat[keep], ext[keep], col[keep], rects[keep]
    TS = 32
    start, lst, ntx = build_tiles(rects, H, W, TS)
    img = np.zeros((H, W, 3), np.float32)
    kernel(img, pos, right, up, fwd, f, cx, cy, cen, half, cth, sth, mat, ext, col, start, lst, TS, ntx,
           bg, sh, x0 + SHX0, SHZ0, SHRES, LKEY, LFILL)
    img = cv2.resize(img, (W // SS, H // SS), interpolation=cv2.INTER_AREA)
    h2, w2 = img.shape[:2]
    yy, xx = np.mgrid[0:h2, 0:w2].astype(np.float32)
    vig = 1 - 0.18 * (((xx / w2 - 0.5) * 1.1) ** 2 + ((yy / h2 - 0.5)) ** 2)
    img = img * vig[..., None]
    img = np.clip(img, 0, 1) ** (1 / 1.0)
    out = (img * 255 + 0.5).astype(np.uint8)
    out = text_overlay(out, t, si)
    return out[..., ::-1].copy()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        fr = int(sys.argv[2]); scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        cv2.imwrite(sys.argv[3], render(fr / TL.FPS, scale))
    else:
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
        w, h = int(W0 * scale), int(H0 * scale)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                              "-r", str(TL.FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                              "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        for fr in range(a, b):
            p.stdin.write(render(fr / TL.FPS, scale).tobytes())
        p.stdin.close(); p.wait()
