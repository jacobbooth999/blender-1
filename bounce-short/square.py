"""'Square' profile: a REAL physics simulation (no scripted bounces).

324 balls on a square plate driven like a speaker. Gravity, restitution and friction at
the plate, ball-ball collisions and rim walls are all simulated with small time steps.
Drive schedule: rigid pumping (balls lock into the beat) -> dome bending mode -> 2x2
checker mode (balls drift sideways on the tilted surface) -> one big thump -> settle.
Tiny initial jitter lets the synced hopping break into real chaos over time.
"""
import math, os
import numpy as np
from numba import njit

FPS = 30
G = 9.81
NG = 18                 # 18 x 18 grid
SP = 0.16               # spacing
BR = 0.06               # ball radius
A_IN = 1.60             # half size of the playing area (inside the rim)
RIM_W, RIM_H = 0.07, 0.08
PLATE_A = A_IN + RIM_W  # outer half size
Y0 = 0.30               # rest height of plate top
E_PLATE, MU, E_BALL, E_WALL = 0.62, 0.25, 0.80, 0.5
DT = 1.0 / 2400
DURATION = 31.0
NFRAMES = int(DURATION * FPS)
LM = 2 * A_IN
TP = 25.6               # final thump


def env(t, a, b, c, d):
    if t <= a or t >= d: return 0.0
    if t < b: x = (t - a) / (b - a); return x * x * (3 - 2 * x)
    if t <= c: return 1.0
    x = (d - t) / (d - c); return x * x * (3 - 2 * x)


def drive(t):
    """rigid amplitude, rigid freq, dome amplitude, checker amplitude, mode freq"""
    a0 = 0.20 * env(t, 0.6, 2.5, 9.0, 10.5) + 0.05 * env(t, 9.0, 10.5, 16.5, 18.0)
    a1 = 0.16 * env(t, 9.0, 11.0, 16.5, 18.5)
    a2 = 0.17 * env(t, 17.0, 19.0, 23.5, 25.0)
    return a0, 1.6, a1, a2, 1.75


def thump(t):
    Dp, Ap = 0.18, 0.17
    if TP <= t < TP + Dp:
        x = (t - TP) / Dp
        return Ap * math.sin(math.pi * x), Ap * math.pi / Dp * math.cos(math.pi * x)
    return 0.0, 0.0


def build_drive():
    n = int(DURATION / DT) + 2
    base = np.zeros(n); vbase = np.zeros(n); m1 = np.zeros(n); vm1 = np.zeros(n); m2 = np.zeros(n); vm2 = np.zeros(n)
    ph0 = 0.0; ph1 = 0.0
    for k in range(n):
        t = k * DT
        a0, f0, a1, a2, f1 = drive(t)
        ph0 += 2 * math.pi * f0 * DT; ph1 += 2 * math.pi * f1 * DT
        th, vth = thump(t)
        base[k] = a0 * math.sin(ph0) + th
        vbase[k] = a0 * 2 * math.pi * f0 * math.cos(ph0) + vth
        m1[k] = a1 * math.sin(ph1); vm1[k] = a1 * 2 * math.pi * f1 * math.cos(ph1)
        m2[k] = a2 * math.sin(ph1); vm2[k] = a2 * 2 * math.pi * f1 * math.cos(ph1)
    return base, vbase, m1, vm1, m2, vm2


@njit(cache=True, fastmath=True)
def surf(x, z, b, a1, a2, lm):
    c1x = math.cos(math.pi * x / lm); c1z = math.cos(math.pi * z / lm)
    c2x = math.cos(2 * math.pi * x / lm); c2z = math.cos(2 * math.pi * z / lm)
    y = b + a1 * c1x * c1z + a2 * c2x * c2z
    gx = -a1 * math.pi / lm * math.sin(math.pi * x / lm) * c1z - a2 * 2 * math.pi / lm * math.sin(2 * math.pi * x / lm) * c2z
    gz = -a1 * math.pi / lm * c1x * math.sin(math.pi * z / lm) - a2 * 2 * math.pi / lm * c2x * math.sin(2 * math.pi * z / lm)
    return y, gx, gz, c1x * c1z, c2x * c2z


@njit(cache=True)
def simulate(pos, vel, base, vbase, m1, vm1, m2, vm2, dt, nsteps, fps, nframes, y0, r, a_in, lm,
             e_p, mu, e_b, e_w, g):
    N = pos.shape[0]
    frames = np.zeros((nframes, N, 3))
    imp_t = np.zeros(400000); imp_i = np.zeros(400000, np.int64); imp_v = np.zeros(400000); imp_k = np.zeros(400000, np.int64)
    ni = 0
    cell = 2.2 * r
    nc = int(2 * a_in / cell) + 2
    head = np.full(nc * nc, -1, np.int64); nxt = np.full(N, -1, np.int64)
    last_hit = np.full(N, -1.0)
    fi = 0
    for k in range(nsteps):
        t = k * dt
        while fi < nframes and fi / fps <= t:
            frames[fi] = pos; fi += 1
        for i in range(N):
            vel[i, 1] -= g * dt
            pos[i, 0] += vel[i, 0] * dt; pos[i, 1] += vel[i, 1] * dt; pos[i, 2] += vel[i, 2] * dt
            # rim walls
            for a in (0, 2):
                if pos[i, a] > a_in - r:
                    pos[i, a] = a_in - r
                    if vel[i, a] > 0: vel[i, a] = -e_w * vel[i, a]
                elif pos[i, a] < -a_in + r:
                    pos[i, a] = -a_in + r
                    if vel[i, a] < 0: vel[i, a] = -e_w * vel[i, a]
            # plate
            ys, gx, gz, p1, p2 = surf(pos[i, 0], pos[i, 2], y0 + base[k], m1[k], m2[k], lm)
            if pos[i, 1] - r < ys:
                pos[i, 1] = ys + r
                nx, ny, nz = -gx, 1.0, -gz
                nl = math.sqrt(nx * nx + ny * ny + nz * nz); nx /= nl; ny /= nl; nz /= nl
                us = vbase[k] + vm1[k] * p1 + vm2[k] * p2
                rx, ry, rz = vel[i, 0], vel[i, 1] - us, vel[i, 2]
                vn = rx * nx + ry * ny + rz * nz
                if vn < 0:
                    tx, ty, tz = rx - vn * nx, ry - vn * ny, rz - vn * nz
                    vt = math.sqrt(tx * tx + ty * ty + tz * tz)
                    e = e_p if vn < -0.08 else 0.0
                    f = 0.0
                    if vt > 1e-9: f = min(1.0, mu * (1 + e) * (-vn) / vt)
                    rx = tx * (1 - f) - e * vn * nx; ry = ty * (1 - f) - e * vn * ny; rz = tz * (1 - f) - e * vn * nz
                    vel[i, 0] = rx; vel[i, 1] = ry + us; vel[i, 2] = rz
                    if -vn > 0.25 and ni < imp_t.shape[0] and t - last_hit[i] > 0.03:
                        imp_t[ni] = t; imp_i[ni] = i; imp_v[ni] = -vn; imp_k[ni] = 0; ni += 1; last_hit[i] = t
        # ball-ball collisions via uniform grid
        for c in range(nc * nc): head[c] = -1
        for i in range(N):
            cx = int((pos[i, 0] + a_in) / cell); cz = int((pos[i, 2] + a_in) / cell)
            cx = min(max(cx, 0), nc - 1); cz = min(max(cz, 0), nc - 1)
            c = cz * nc + cx
            nxt[i] = head[c]; head[c] = i
        for i in range(N):
            cx = int((pos[i, 0] + a_in) / cell); cz = int((pos[i, 2] + a_in) / cell)
            cx = min(max(cx, 0), nc - 1); cz = min(max(cz, 0), nc - 1)
            for ddz in (-1, 0, 1):
                for ddx in (-1, 0, 1):
                    xx = cx + ddx; zz = cz + ddz
                    if xx < 0 or zz < 0 or xx >= nc or zz >= nc: continue
                    j = head[zz * nc + xx]
                    while j >= 0:
                        if j > i:
                            dx = pos[j, 0] - pos[i, 0]; dy = pos[j, 1] - pos[i, 1]; dz = pos[j, 2] - pos[i, 2]
                            d2 = dx * dx + dy * dy + dz * dz
                            if d2 < 4 * r * r and d2 > 1e-14:
                                d = math.sqrt(d2); nx, ny, nz = dx / d, dy / d, dz / d
                                ov = 2 * r - d
                                pos[i, 0] -= nx * ov / 2; pos[i, 1] -= ny * ov / 2; pos[i, 2] -= nz * ov / 2
                                pos[j, 0] += nx * ov / 2; pos[j, 1] += ny * ov / 2; pos[j, 2] += nz * ov / 2
                                vn = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny + (vel[i, 2] - vel[j, 2]) * nz
                                if vn > 0:
                                    J = (1 + e_b) / 2 * vn
                                    vel[i, 0] -= J * nx; vel[i, 1] -= J * ny; vel[i, 2] -= J * nz
                                    vel[j, 0] += J * nx; vel[j, 1] += J * ny; vel[j, 2] += J * nz
                                    if vn > 0.4 and ni < imp_t.shape[0]:
                                        imp_t[ni] = t; imp_i[ni] = i; imp_v[ni] = vn; imp_k[ni] = 1; ni += 1
                        j = nxt[j]
    while fi < nframes:
        frames[fi] = pos; fi += 1
    return frames, imp_t[:ni], imp_i[:ni], imp_v[:ni], imp_k[:ni]


CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "square_sim.npz")


def run():
    rng = np.random.default_rng(2)
    g = (np.arange(NG) - (NG - 1) / 2) * SP
    gx, gz = np.meshgrid(g, g)
    pos = np.stack([gx.ravel(), np.full(NG * NG, Y0 + BR), gz.ravel()], 1)
    pos[:, 0] += rng.normal(0, 1e-4, len(pos)); pos[:, 2] += rng.normal(0, 1e-4, len(pos))
    vel = np.zeros_like(pos)
    drv = build_drive()
    nsteps = int(DURATION / DT)
    frames, it, ii, iv, ik = simulate(pos, vel, *drv, DT, nsteps, float(FPS), NFRAMES, Y0, BR, A_IN, LM,
                                      E_PLATE, MU, E_BALL, E_WALL, G)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, frames=frames, it=it, ii=ii, iv=iv, ik=ik)
    return frames, it, ii, iv, ik


def load():
    if not os.path.exists(CACHE):
        return run()
    d = np.load(CACHE)
    return d["frames"], d["it"], d["ii"], d["iv"], d["ik"]


def plate_state(t):
    """plate rigid offset, dome amp, checker amp at time t (same drive as the simulation)"""
    k = int(round(t / DT))
    global _DRV
    try:
        _DRV
    except NameError:
        _DRV = build_drive()
    k = min(k, len(_DRV[0]) - 1)
    return _DRV[0][k], _DRV[2][k], _DRV[4][k]


if __name__ == "__main__":
    import time
    t0 = time.time(); fr, it, ii, iv, ik = run()
    print("sim", round(time.time() - t0, 1), "s; impacts", len(it), "(ball-ball", int(ik.sum()), ")")
    y = fr[:, :, 1] - (Y0 + BR)
    for s in range(0, NFRAMES, 60):
        print(f"t={s/FPS:5.1f}  max h={y[s].max():.2f}  spread xz std={fr[s,:,0].std():.3f}")
