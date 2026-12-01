import sys, os, math, random, bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import toon as T

F_END = 480  # 20 s
scn = T.reset(F_END, seed=21)
T.world_light(sun_dir=(-0.5, 0.45, 1.0))
T.ground()
T.pan(handle_angle=192)
T.fire_ring(seed=3.0)
cam = T.camera("Cam", [(1, (0.0, -0.15, 0.60)), (F_END, (-0.02, -0.12, 0.52))],
               [(1, (0.0, 0.0, 0.0)), (F_END, (0.0, 0.0, 0.0))], lens=40)
scn.camera = cam

L, RAD = 0.155, 0.0165


def sausage_mesh(name, bend, seed):
    NU, NV = 48, 20
    verts, faces = [], []
    for i in range(NU + 1):
        u = i / NU
        s = 2 * u - 1
        # rounded ends with a little twisted nub
        if abs(s) > 0.82:
            k = (abs(s) - 0.82) / 0.18
            r = RAD * math.sqrt(max(0.0, 1 - k * k)) * (1 - 0.15 * k)
        else:
            r = RAD * (1 + 0.025 * math.sin(u * 17 + seed))
        x = (u - 0.5) * L
        yoff = bend * (1 - s * s)
        for j in range(NV):
            a = 2 * math.pi * j / NV
            verts.append((x, yoff + r * math.cos(a), r * math.sin(a)))
    for i in range(NU):
        for j in range(NV):
            a = i * NV + j; b = i * NV + (j + 1) % NV
            faces.append((a, b, b + NV, a + NV))
    # end caps
    verts.append((-L / 2 - 0.004, 0, 0)); verts.append((L / 2 + 0.004, 0, 0))
    c0, c1 = len(verts) - 2, len(verts) - 1
    for j in range(NV):
        faces.append((c0, (j + 1) % NV, j))
        faces.append((c1, NU * NV + j, NU * NV + (j + 1) % NV))
    return T.mesh_obj(name, verts, faces)


def sausage_mat(cook_a, cook_b, seed):
    """cook_a browns the local -Z side, cook_b the local +Z side."""
    t = T.NT("Sausage")
    co = t.coord('Object')
    x, y, z = t.sep(co)
    zr = t.math('DIVIDE', z, RAD)
    ca = t.value(cook_a)
    cb = t.value(cook_b)
    nz = t.noise(co, 80.0, 3.0, w=seed)
    mask_a = t.math('MULTIPLY', t.step(t.math('ADD', t.math('MULTIPLY', zr, -1.0), t.math('MULTIPLY', nz, 0.5)), t.math('SUBTRACT', 0.9, t.math('MULTIPLY', ca, 1.2))), t.step(ca, 0.05))
    mask_b = t.math('MULTIPLY', t.step(t.math('ADD', zr, t.math('MULTIPLY', nz, 0.5)), t.math('SUBTRACT', 0.9, t.math('MULTIPLY', cb, 1.2))), t.step(cb, 0.05))
    raw = t.mix(t.step(nz, 0.6), (0.93, 0.56, 0.50), (0.86, 0.47, 0.42))
    lvl = t.math('MAXIMUM', t.math('MULTIPLY', mask_a, ca), t.math('MULTIPLY', mask_b, cb))
    brown = t.mix(t.mrange(lvl, 0.2, 0.9), (0.80, 0.45, 0.25), (0.55, 0.26, 0.10))
    c = t.mix(t.step(lvl, 0.01), raw, brown)
    # char stripes on the browned side
    stripe = t.step(t.math('SINE', t.math('ADD', t.math('MULTIPLY', x, 110.0), t.math('MULTIPLY', nz, 4.0))), 0.94)
    c = t.mix(t.math('MULTIPLY', stripe, t.step(lvl, 0.6)), c, (0.38, 0.17, 0.06))
    t.toon(c, spec=1.0, spec_edge=0.5, rough=0.14, shade=(0.75, 0.6, 0.7), deep=(0.5, 0.38, 0.5), rim=0.4, hi=0.35)
    return t.mat


YS = [-0.072, -0.036, 0.0, 0.036, 0.072]
sausages = []
for i, y in enumerate(YS):
    seed = i * 1.7
    o = sausage_mesh(f"Sausage{i}", random.uniform(-0.006, 0.006), seed)
    o.location = (random.uniform(-0.006, 0.006), y, RAD - 0.001)
    sausages.append(o)

# ---- tongs choreography: two flipping rounds
tg, arms = T.tongs()
REST = Vector((0.34, 0.20, 0.20))
tg.rotation_euler = (0, math.radians(-25), 0)
T.key(tg, 'location', 1, tuple(REST))
T.key(tg, 'rotation_euler', 1)
T.tongs_open(arms, 1, 0.022)

rounds = [100, 290]
per = 16
flip_frames = {i: [] for i in range(len(sausages))}
for r_i, start in enumerate(rounds):
    T.key(tg, 'location', start - 12, tuple(REST))
    for i, o in enumerate(sausages):
        f = start + i * per
        end_pt = Vector((o.location.x + L / 2 - 0.022, o.location.y, o.location.z))
        rot0 = math.pi * (r_i)            # cumulative flips around x
        T.key(tg, 'location', f, tuple(end_pt + Vector((0, 0, 0.03))))
        T.tongs_open(arms, f, 0.022)
        T.key(tg, 'rotation_euler', f, (rot0, math.radians(-25), 0))
        T.key(tg, 'location', f + 4, tuple(end_pt))
        T.tongs_open(arms, f + 4, RAD * 0.95)
        T.key(o, 'location', f + 4, tuple(o.location))
        T.key(o, 'rotation_euler', f + 4, (rot0, 0, 0))
        lift = Vector((0, 0, 0.035))
        T.key(o, 'location', f + 8, tuple(Vector(o.location) + lift))
        T.key(o, 'rotation_euler', f + 8, (rot0 + math.pi / 2, 0, 0))
        T.key(tg, 'location', f + 8, tuple(end_pt + lift))
        T.key(tg, 'rotation_euler', f + 8, (rot0 + math.pi / 2, math.radians(-25), 0))
        T.key(o, 'location', f + 12, (o.location.x, o.location.y, RAD - 0.001))
        T.key(o, 'rotation_euler', f + 12, (rot0 + math.pi, 0, 0))
        T.key(tg, 'location', f + 12, tuple(end_pt))
        T.key(tg, 'rotation_euler', f + 12, (rot0 + math.pi, math.radians(-25), 0))
        T.tongs_open(arms, f + 12, RAD * 0.95)
        T.tongs_open(arms, f + 14, 0.022)
        T.key(tg, 'rotation_euler', f + per - 1, (rot0 + math.pi, math.radians(-25), 0))
        flip_frames[i].append(f + 12)
        T.droplet_burst((o.location.x, o.location.y), f + 12, n=6, speed=(0.35, 0.65), spread=0.3)
    T.key(tg, 'location', start + len(sausages) * per + 10, tuple(REST))
    T.key(tg, 'rotation_euler', start + len(sausages) * per + 10, (math.pi * (r_i + 1), math.radians(-25), 0))

# ---- browning schedule per sausage (side down browns)
for i, o in enumerate(sausages):
    f1, f2 = flip_frames[i]
    ca = [(1, 0.0), (8, 0.15), (f1, 0.85), (f2, 0.85), (F_END, 1.0)]
    cb = [(1, 0.0), (f1, 0.0), (f1 + 4, 0.15), (f2, 0.9), (F_END, 0.92)]
    o.data.materials.append(sausage_mat(ca, cb, i * 1.7))
    T.outline(o, 0.0012)

# bubbles hugging the sausages
pts = []
for o in sausages:
    for _ in range(18):
        x = o.location.x + random.uniform(-L / 2, L / 2) * 0.95
        side = random.choice((-1, 1))
        pts.append((x, o.location.y + side * RAD * random.uniform(1.0, 1.25), 0.001, 1))
for _ in range(40):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(0.0, 0.115)
    pts.append((r * math.cos(a), r * math.sin(a), 0.0008, 1))
T.bubbles(pts, F_END, size=0.0022)
for f in range(30, F_END, 45):
    o = random.choice(sausages)
    T.droplet_burst((o.location.x + random.uniform(-0.05, 0.05), o.location.y), f, n=4, speed=(0.3, 0.6))

T.steam(cam, [(-0.04, 0.04, 0.03, 0.16, 0.22), (0.05, -0.02, 0.03, 0.14, 0.2)], F_END,
        strength_keys=[(1, 0.6), (200, 0.85), (F_END, 0.95)])
T.render_settings()
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
