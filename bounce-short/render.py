"""Software renderer for the Resonance Plate short (numba + numpy + OpenCV).

Usage: python3 render.py still <frame> out.png [scale]
       python3 render.py chunk <start> <end> out.mp4 [scale]
"""
import sys, math, subprocess
import numpy as np, cv2
from numba import njit
import choreo as C

W0, H0 = 1080, 1920
SS = 2  # supersampling

PAL = np.array([
    [0.0, 0.32, 0.08, 0.78],
    [0.22, 0.62, 0.10, 0.88],
    [0.45, 1.00, 0.20, 0.55],
    [0.70, 1.00, 0.50, 0.16],
    [0.90, 1.00, 0.82, 0.22],
    [1.00, 1.00, 0.95, 0.55],
])


def palette(x):
    x = np.clip(x, 0, 1)
    out = np.empty((len(x), 3))
    for ch in range(3):
        out[:, ch] = np.interp(x, PAL[:, 0], PAL[:, ch + 1])
    return out


def smooth_bump(t, a, b, c, d):
    if t <= a or t >= d: return 0.0
    if t < b: x = (t - a) / (b - a); return x * x * (3 - 2 * x)
    if t <= c: return 1.0
    x = (d - t) / (d - c); return x * x * (3 - 2 * x)


def camera(t):
    ph = 2 * math.pi * t / C.DURATION
    if C.PROFILE in ("grow", "snake"):
        GR = __import__(C.PROFILE)
        kc = GR.ring_count(t)
        rc = (kc - 1 + 0.75) * C.D
        ap = GR.apex_for(kc)
        fin = GR.CYCLES[-1]["t0"]
        push = smooth_bump(t, fin - 0.6, fin + 0.6, fin + 1.6, fin + 3.5)
        az = math.radians(30 * math.sin(ph))  # hexagon: a little more turn to show the facets
        el = math.radians(33 + 3 * math.sin(2 * ph) + 2 * push)
        dist = 3.9 * rc + 0.9 * ap + 0.6 + 1.2 * push
        tgt = np.array([0.0, C.PLATE_TOP + 0.42 * ap + 0.8 * push, 0.0])
        pos = tgt + dist * np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)])
        fwd = tgt - pos; fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        return pos, right, up, fwd
    fin = C.CYCLES[-1]["t0"]
    if C.PROFILE == "elise":
        import elise as EL
        fin = EL.T_FINAL - 1.6
    push = smooth_bump(t, fin - 1.0, fin + 0.9, fin + 1.6, fin + 4.0)
    az = math.radians(14 * math.sin(ph))
    el = math.radians(31 + 3 * math.sin(2 * ph) + 3 * push)
    dist = 14.2 - 0.0 * push
    ty = 1.75 + 0.9 * push
    tgt = np.array([0.0, ty, 0.0])
    pos = tgt + dist * np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)])
    fwd = tgt - pos; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return pos, right, up, fwd


@njit(cache=True, fastmath=True)
def side_hit(ox, oy, oz, dx, dy, dz, PR, ytop):
    a = dx * dx + dz * dz
    if a < 1e-12: return -1.0
    b = 2 * (ox * dx + oz * dz)
    c = ox * ox + oz * oz - PR * PR
    disc = b * b - 4 * a * c
    if disc < 0: return -1.0
    sq = math.sqrt(disc)
    t1 = (-b - sq) / (2 * a)
    if t1 > 1e-4:
        y = oy + t1 * dy
        if 0.0 <= y <= ytop: return t1
    return -1.0


@njit(cache=True, fastmath=True)
def side_color(x, y, z, PR, ytop):
    nx = x / PR; nz = z / PR
    lam = max(0.0, -0.6 * nx + 0.8 * nz)
    v = 0.018 + 0.055 * lam
    v *= 0.55 + 0.45 * (y / ytop)
    # bevel highlight near top edge
    e = (ytop - y) / 0.02
    if e < 1.0: v += 0.10 * (1 - e) * (0.4 + 0.6 * lam)
    return v


@njit(cache=True, fastmath=True)
def background(img, kind, gw, pos, right, up, fwd, f, cx, cy, PR, ytop, D, glow_r, glow_a, glow_s, glow_col):
    H, W = kind.shape
    ox, oy, oz = pos[0], pos[1], pos[2]
    for py in range(H):
        for px in range(W):
            a = (px - cx) / f; b = -(py - cy) / f
            dx = fwd[0] + a * right[0] + b * up[0]
            dy = fwd[1] + a * right[1] + b * up[1]
            dz = fwd[2] + a * right[2] + b * up[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= n; dy /= n; dz /= n
            r = 0.0; g = 0.0; bl = 0.0; k = 0; w = 0.0
            hit = False
            if dy < 0:
                t = (ytop - oy) / dy
                x = ox + t * dx; z = oz + t * dz
                rr = math.sqrt(x * x + z * z)
                if rr < PR:
                    hit = True; k = 2
                    base = 0.060 + 0.035 * (1 - rr / PR)
                    m = (rr / D) % 1.0
                    ridge = math.exp(-((m - 0.5) ** 2) / (2 * 0.06 ** 2))
                    groove = math.exp(-(m ** 2 + 0.0) / (2 * 0.07 ** 2)) + math.exp(-((1 - m) ** 2) / (2 * 0.07 ** 2))
                    v = base * (0.8 + 0.6 * ridge - 0.35 * groove)
                    # soft sheen from a big light behind/left
                    rx, ry, rz = dx, -dy, dz
                    s = rx * -0.35 + ry * 0.75 + rz * -0.55
                    v += 0.035 * max(0.0, s) ** 6
                    # rim bevel
                    e = (PR - rr) / 0.035
                    if e < 1.0:
                        v += 0.12 * (1 - e) * (0.5 + 0.5 * max(0.0, -x / rr * 0.7 - z / rr * 0.3 + 0.3))
                    r = v; g = v; bl = v * 1.08
                    # launch glow wave travelling outward along the ridges
                    for gi in range(glow_r.shape[0]):
                        if glow_a[gi] > 0:
                            gg = glow_a[gi] * math.exp(-((rr - glow_r[gi]) ** 2) / (2 * glow_s[gi] ** 2)) * (0.35 + 0.65 * ridge)
                            r += gg * glow_col[gi, 0]; g += gg * glow_col[gi, 1]; bl += gg * glow_col[gi, 2]
                else:
                    ts = side_hit(ox, oy, oz, dx, dy, dz, PR, ytop)
                    if ts > 0:
                        hit = True; k = 3
                        v = side_color(ox + ts * dx, oy + ts * dy, oz + ts * dz, PR, ytop)
                        r = v; g = v; bl = v * 1.1
            else:
                ts = side_hit(ox, oy, oz, dx, dy, dz, PR, ytop)
                if ts > 0:
                    hit = True; k = 3
                    v = side_color(ox + ts * dx, oy + ts * dy, oz + ts * dz, PR, ytop)
                    r = v; g = v; bl = v * 1.1
            if not hit:
                if dy < 0:
                    t = -oy / dy
                    x = ox + t * dx; z = oz + t * dz
                    rr = math.sqrt(x * x + z * z)
                    k = 1
                    spot = math.exp(-(rr * rr) / (2 * (PR * 1.25) ** 2))
                    v = 0.004 + 0.022 * spot
                    r = v; g = v; bl = v * 1.15
                    w = 0.55 * math.exp(-max(0.0, rr - PR) / 2.2)
                    # mirrored plate side
                    ts = side_hit(x, 0.0, z, dx, -dy, dz, PR, ytop)
                    if ts > 0:
                        v2 = side_color(x + ts * dx, -ts * dy, z + ts * dz, PR, ytop)
                        r += w * v2; g += w * v2; bl += w * v2 * 1.1
                        w = 0.0
                else:
                    v = 0.006 + 0.006 * max(0.0, 1 - b)
                    r = v; g = v; bl = v * 1.2
            img[py, px, 0] = r; img[py, px, 1] = g; img[py, px, 2] = bl
            kind[py, px] = k; gw[py, px] = w


@njit(cache=True, fastmath=True)
def hex_side(ox, oy, oz, dx, dy, dz, a, ytop):
    """ray vs hexagonal prism side walls; returns (t, nx, nz) or t<0."""
    enter = -1e30; ext = 1e30; bnx = 0.0; bnz = 0.0
    for j in range(3):
        ang = math.radians(30.0 + 60.0 * j)
        nx = math.cos(ang); nz = math.sin(ang)
        oj = ox * nx + oz * nz; dj = dx * nx + dz * nz
        if abs(dj) < 1e-9:
            if abs(oj) > a: return -1.0, 0.0, 0.0
            continue
        t1 = (-a - oj) / dj; t2 = (a - oj) / dj
        tn = min(t1, t2); tf = max(t1, t2)
        if tn > enter:
            enter = tn
            sg = -1.0 if dj > 0 else 1.0
            bnx = nx * sg; bnz = nz * sg
        ext = min(ext, tf)
    if enter < ext and enter > 1e-4:
        y = oy + enter * dy
        if 0.0 <= y <= ytop: return enter, bnx, bnz
    return -1.0, 0.0, 0.0


@njit(cache=True, fastmath=True)
def hex_side_color(nx, nz, y, ytop):
    lam = max(0.0, -0.6 * nx + 0.8 * nz)
    v = 0.018 + 0.06 * lam
    v *= 0.55 + 0.45 * (y / ytop)
    e = (ytop - y) / 0.02
    if e < 1.0: v += 0.10 * (1 - e) * (0.4 + 0.6 * lam)
    return v


@njit(cache=True, fastmath=True)
def hexproj(x, z):
    m = 0.0
    for j in range(3):
        ang = math.radians(30.0 + 60.0 * j)
        m = max(m, abs(x * math.cos(ang) + z * math.sin(ang)))
    return m


@njit(cache=True, fastmath=True)
def background_hex(img, kind, gw, pos, right, up, fwd, f, cx, cy, Rc, ytop, D, glow_r, glow_a, glow_s, glow_col, spotR):
    H, W = kind.shape
    ox, oy, oz = pos[0], pos[1], pos[2]
    a = Rc * 0.8660254
    for py in range(H):
        for px in range(W):
            aa = (px - cx) / f; bb = -(py - cy) / f
            dx = fwd[0] + aa * right[0] + bb * up[0]
            dy = fwd[1] + aa * right[1] + bb * up[1]
            dz = fwd[2] + aa * right[2] + bb * up[2]
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= n; dy /= n; dz /= n
            r = 0.0; g = 0.0; bl = 0.0; k = 0; w = 0.0
            hit = False
            if dy < 0:
                t = (ytop - oy) / dy
                x = ox + t * dx; z = oz + t * dz
                pj = hexproj(x, z)
                if pj < a:
                    hit = True; k = 2
                    hd = pj / 0.8660254
                    base = 0.060 + 0.035 * (1 - hd / Rc)
                    m = (hd / D) % 1.0
                    ridge = math.exp(-((m - 0.5) ** 2) / (2 * 0.06 ** 2))
                    groove = math.exp(-(m ** 2) / (2 * 0.07 ** 2)) + math.exp(-((1 - m) ** 2) / (2 * 0.07 ** 2))
                    v = base * (0.8 + 0.6 * ridge - 0.35 * groove)
                    s = dx * -0.35 + (-dy) * 0.75 + dz * -0.55
                    v += 0.035 * max(0.0, s) ** 6
                    e = (a - pj) / 0.03
                    if e < 1.0:
                        v += 0.12 * (1 - e)
                    r = v; g = v; bl = v * 1.08
                    for gi in range(glow_r.shape[0]):
                        if glow_a[gi] > 0:
                            gg = glow_a[gi] * math.exp(-((hd - glow_r[gi]) ** 2) / (2 * glow_s[gi] ** 2)) * (0.35 + 0.65 * ridge)
                            r += gg * glow_col[gi, 0]; g += gg * glow_col[gi, 1]; bl += gg * glow_col[gi, 2]
            if not hit:
                ts, nx, nz = hex_side(ox, oy, oz, dx, dy, dz, a, ytop)
                if ts > 0:
                    hit = True; k = 3
                    v = hex_side_color(nx, nz, oy + ts * dy, ytop)
                    r = v; g = v; bl = v * 1.1
            if not hit:
                if dy < 0:
                    t = -oy / dy
                    x = ox + t * dx; z = oz + t * dz
                    rr = math.sqrt(x * x + z * z)
                    k = 1
                    spot = math.exp(-(rr * rr) / (2 * (spotR * 1.25) ** 2))
                    v = 0.004 + 0.022 * spot
                    r = v; g = v; bl = v * 1.15
                    w = 0.55 * math.exp(-max(0.0, rr - Rc) / (0.8 * spotR + 0.3))
                    ts, nx, nz = hex_side(x, 0.0, z, dx, -dy, dz, a, ytop)
                    if ts > 0:
                        v2 = hex_side_color(nx, nz, -ts * dy, ytop)
                        r += w * v2; g += w * v2; bl += w * v2 * 1.1
                        w = 0.0
                else:
                    v = 0.006 + 0.006 * max(0.0, 1 - bb)
                    r = v; g = v; bl = v * 1.2
            img[py, px, 0] = r; img[py, px, 1] = g; img[py, px, 2] = bl
            kind[py, px] = k; gw[py, px] = w


@njit(cache=True, fastmath=True)
def draw_balls(img, sx, sy, sr, col, order, gain, Lx, Ly, Lz):
    H, W = img.shape[0], img.shape[1]
    Hx = Lx; Hy = Ly; Hz = Lz + 1.0
    hn = math.sqrt(Hx * Hx + Hy * Hy + Hz * Hz); Hx /= hn; Hy /= hn; Hz /= hn
    for ii in range(order.shape[0]):
        i = order[ii]
        rad = sr[i]
        if rad < 0.3: continue
        x0 = int(math.floor(sx[i] - rad - 1)); x1 = int(math.ceil(sx[i] + rad + 1))
        y0 = int(math.floor(sy[i] - rad - 1)); y1 = int(math.ceil(sy[i] + rad + 1))
        if x1 < 0 or y1 < 0 or x0 >= W or y0 >= H: continue
        x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W - 1); y1 = min(y1, H - 1)
        cr = col[i, 0]; cg = col[i, 1]; cb = col[i, 2]
        for py in range(y0, y1 + 1):
            for px in range(x0, x1 + 1):
                ddx = (px + 0.5 - sx[i]); ddy = (py + 0.5 - sy[i])
                dist = math.sqrt(ddx * ddx + ddy * ddy)
                cov = rad - dist + 0.5
                if cov <= 0: continue
                if cov > 1: cov = 1.0
                nx = ddx / rad; ny = -ddy / rad
                d2 = nx * nx + ny * ny
                if d2 > 1: d2 = 1.0
                nz = math.sqrt(1 - d2)
                diff = max(0.0, nx * Lx + ny * Ly + nz * Lz)
                spec = max(0.0, nx * Hx + ny * Hy + nz * Hz) ** 48
                rim = (1 - nz) ** 3
                sh = 0.22 + 0.95 * diff
                rr = (cr * sh + spec * (0.55 + 0.45 * cr) + rim * cr * 0.35) * gain
                gg = (cg * sh + spec * (0.55 + 0.45 * cg) + rim * cg * 0.35) * gain
                bb = (cb * sh + spec * (0.55 + 0.45 * cb) + rim * cb * 0.35) * gain
                img[py, px, 0] = img[py, px, 0] * (1 - cov) + rr * cov
                img[py, px, 1] = img[py, px, 1] * (1 - cov) + gg * cov
                img[py, px, 2] = img[py, px, 2] * (1 - cov) + bb * cov


def project(P, pos, right, up, fwd, f, cx, cy):
    v = P - pos
    xc = v @ right; yc = v @ up; zc = v @ fwd
    sx = cx + f * xc / zc; sy = cy - f * yc / zc
    return sx, sy, zc


def frame_state_elise(t):
    import elise as EL
    hs, since = EL.ring_states(t)
    h = np.array([hs[p] for p in EL.BALL_PITCH])
    po = C.plate_offset(t)
    y = C.REST_Y + h + np.where(h <= 0, po, 0.0)
    col = palette((h / 3.2) ** 0.85)
    fl_ring = np.array([math.exp(-since[p] / 0.16) for p in EL.RING_PITCH])
    fl = fl_ring[C.RING]
    col = col * (1 + 0.8 * fl[:, None]) + 0.45 * fl[:, None]
    flash = 0.0
    if t >= EL.T_FINAL:
        flash = math.exp(-(t - EL.T_FINAL) * 3.0)
        col = col * (1 + 0.6 * flash) + 0.3 * flash
    gr, ga, gs, gc = [], [], [], []
    for k in range(C.K):
        if fl_ring[k] > 0.02:
            gr.append(k * C.D); ga.append(0.9 * fl_ring[k]); gs.append(0.07)
            gc.append(palette(np.array([0.35 + 0.6 * k / C.K]))[0])
    if t >= EL.T_FINAL:
        tl = t - EL.T_FINAL
        gr.append(tl * 5.0); ga.append(1.2 * math.exp(-tl * 1.5)); gs.append(0.28); gc.append([1.0, 0.25, 0.85])
    if t >= EL.LAUNCH:
        tl = t - EL.LAUNCH
        gr.append(tl * 7.0); ga.append(0.55 * math.exp(-tl * 2.2)); gs.append(0.28); gc.append([1.0, 0.25, 0.85])
    if not gr:
        gr, ga, gs, gc = [0.0], [0.0], [0.1], [[0, 0, 0]]
    return y, col, po, (np.array(gr), np.array(ga), np.array(gs), np.array(gc, float)), flash


def frame_state_grow(t):
    GR = __import__(C.PROFILE)
    h, vis, ci = GR.state(t)
    po = C.plate_offset(t)
    y = C.REST_Y + h + np.where(h <= 0, po, 0.0)
    c = GR.CYCLES[max(ci, 0)]
    col = GR.colors(h, c["apex"])
    flash = 0.0
    fin = GR.CYCLES[-1]
    tl = t - (fin["t0"] + fin["tmax"])
    if tl >= 0:
        flash = math.exp(-tl * 3.2)
        col = col * (1 + 0.7 * flash) + 0.3 * flash
    gr, ga, gs, gc = [], [], [], []
    if ci >= 0:
        tau = t - c["t0"]
        gr.append(tau * 5.0); ga.append(0.5 * math.exp(-tau * 2.2)); gs.append(0.22)
        gc.append(GR.colors(np.zeros(1), 1.0)[0] if False else [1.0, 0.3, 0.85])
        # newest ring lights its groove when it lands
        if ci > 0:
            pc = GR.CYCLES[ci - 1]
            if pc["new"] >= 0:
                k = pc["new"]; amp = math.exp(-tau / 0.35)
                kc_col = GR.colors(np.zeros(GR.N), 1.0)[np.argmax(GR.RING == k)]
                gr.append(k * C.D); ga.append(1.4 * amp); gs.append(0.06); gc.append(list(kc_col))
    if tl >= 0:
        gr.append(tl * 5.0); ga.append(1.2 * math.exp(-tl * 1.5)); gs.append(0.3); gc.append([1.0, 0.9, 0.6])
    if not gr:
        gr, ga, gs, gc = [0.0], [0.0], [0.1], [[0, 0, 0]]
    return y, col, po, (np.array(gr), np.array(ga), np.array(gs), np.array(gc, float)), flash, vis


def frame_state(t):
    if C.PROFILE in ("grow", "snake"):
        return frame_state_grow(t)
    if C.PROFILE == "elise":
        return frame_state_elise(t)
    h, ci = C.heights(t)
    po = C.plate_offset(t)
    on = h <= 0
    y = C.REST_Y + h + np.where(on, po, 0.0)
    flash = 0.0
    fin = C.CYCLES[-1]
    tl = t - (fin["t0"] + fin["tmax"])
    if tl >= 0: flash = math.exp(-tl * 3.2)
    cval = h / 3.2
    col = palette(cval ** 0.85)
    col = col * (1 + 0.9 * flash) + flash * 0.35
    # glow wave from latest launch
    glow_r, glow_a = 0.0, 0.0
    if ci >= 0 and C.CYCLES[ci]["name"] != "drop":
        tau = t - C.CYCLES[ci]["t0"]
        glow_r = tau * 7.0
        glow_a = 0.55 * math.exp(-tau * 2.2) * (1.8 if C.CYCLES[ci]["name"] == "finale" else 1.0)
    if tl >= 0:
        glow_r = tl * 5.0; glow_a = max(glow_a, 1.2 * math.exp(-tl * 1.5))
    glows = (np.array([glow_r]), np.array([glow_a]), np.array([0.28]), np.array([[1.0, 0.25, 0.85]]))
    return y, col, po, glows, flash


def render(t, scale=1.0):
    W = int(W0 * scale) * SS; H = int(H0 * scale) * SS
    f = 1820.0 * scale * SS
    cx, cy = W / 2, H / 2
    pos, right, up, fwd = camera(t)
    st = frame_state(t)
    y, col, po, glows, flash = st[:5]
    vis = st[5] if len(st) > 5 else np.ones(C.N)
    ytop = C.PLATE_TOP + po
    img = np.zeros((H, W, 3), np.float32)
    kind = np.zeros((H, W), np.uint8); gw = np.zeros((H, W), np.float32)
    if C.PROFILE in ("grow", "snake"):
        GR = __import__(C.PROFILE)
        rc = (GR.ring_count(t) - 1 + 0.75) * C.D
        background_hex(img, kind, gw, pos, right, up, fwd, f, cx, cy, rc, ytop, C.D, *glows, rc)
        bpx = f * C.BR / np.linalg.norm(pos)
    else:
        background(img, kind, gw, pos, right, up, fwd, f, cx, cy, C.PLATE_R, ytop, C.D, *glows)
        bpx = 7.0 * scale * SS
    L = np.array([-0.45, 0.62, 0.64]); L /= np.linalg.norm(L)

    def pts(yy):
        return np.stack([C.X, yy, C.Z], 1)

    # 1) ground mirror (balls mirrored about y=0)
    P = pts(-y)
    sx, sy, zc = project(P, pos, right, up, fwd, f, cx, cy)
    refl = np.zeros_like(img)
    order = np.argsort(-zc)
    draw_balls(refl, sx, sy, f * C.BR / zc * vis, col.astype(np.float64), order, 1.0, L[0], -L[1], L[2])
    refl = cv2.GaussianBlur(refl, (0, 0), max(1.0, 0.36 * bpx))
    m = (kind == 1).astype(np.float32) * gw
    img += refl * m[..., None]

    # 2) glossy plate top (balls mirrored about plate top)
    P = pts(2 * ytop - y)
    sx, sy, zc = project(P, pos, right, up, fwd, f, cx, cy)
    gl = np.zeros_like(img)
    order = np.argsort(-zc)
    draw_balls(gl, sx, sy, f * C.BR / zc * vis, col.astype(np.float64), order, 1.0, L[0], -L[1], L[2])
    gl = cv2.GaussianBlur(gl, (0, 0), max(2.0, 0.72 * bpx))
    img += gl * (kind == 2)[..., None] * 0.28

    # 3) real balls
    P = pts(y)
    sx, sy, zc = project(P, pos, right, up, fwd, f, cx, cy)
    order = np.argsort(-zc)
    draw_balls(img, sx, sy, f * C.BR / zc * vis, col.astype(np.float64), order, 1.0, L[0], L[1], L[2])

    # downsample, bloom, tonemap
    img = cv2.resize(img, (W // SS, H // SS), interpolation=cv2.INTER_AREA)
    h2, w2 = img.shape[:2]
    small = cv2.resize(img, (w2 // 4, h2 // 4), interpolation=cv2.INTER_AREA)
    br = np.maximum(small - 0.5, 0)
    bloom = cv2.GaussianBlur(br, (0, 0), 3 * scale) * 0.7 + cv2.GaussianBlur(br, (0, 0), 14 * scale) * 0.8
    img += cv2.resize(bloom, (w2, h2), interpolation=cv2.INTER_LINEAR) * (1 + flash)
    knee = 0.75
    img = np.where(img < knee, img, knee + (1 - knee) * np.tanh((img - knee) / (1 - knee)))
    yy, xx = np.mgrid[0:h2, 0:w2].astype(np.float32)
    vig = 1 - 0.35 * (((xx / w2 - 0.5) * 1.2) ** 2 + ((yy / h2 - 0.5)) ** 2)
    img *= vig[..., None]
    rng = np.random.default_rng(int(t * 1000))
    img += rng.normal(0, 0.006, img.shape[:2]).astype(np.float32)[..., None]
    out = np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8)
    return out[..., ::-1]  # BGR


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        fr = int(sys.argv[2]); scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        cv2.imwrite(sys.argv[3], render(fr / C.FPS, scale))
    elif mode == "chunk":
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        scale = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
        w, h = int(W0 * scale), int(H0 * scale)
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                              "-s", f"{w}x{h}", "-r", str(C.FPS), "-i", "-", "-c:v", "libx264",
                              "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", out],
                             stdin=subprocess.PIPE)
        for fr in range(a, b):
            p.stdin.write(render(fr / C.FPS, scale).tobytes())
        p.stdin.close(); p.wait()
