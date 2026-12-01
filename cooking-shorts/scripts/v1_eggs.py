import sys, os, math, random, bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, noise
import toon as T

F_END = 480  # 20 s
scn = T.reset(F_END, seed=11)
T.world_light(sun_dir=(-0.5, 0.45, 1.0))
T.ground()
T.pan(handle_angle=192)
T.fire_ring()

cam = T.camera("Cam", [(1, (0.0, -0.13, 0.62)), (F_END, (0.025, -0.11, 0.52))],
               [(1, (0.0, 0.0, 0.0)), (F_END, (0.004, -0.004, 0.0))], lens=40)
scn.camera = cam


# ------------------------------------------------------------------ eggs
def egg_white_mesh(name, radius, seed):
    base = [random.uniform(-1, 1) for _ in range(6)]

    def R(th):
        v = 1.0
        for k, b in enumerate(base, start=2):
            v += 0.11 / k * b * math.sin(k * th + seed * k)
        return v
    RINGS, SEG = 16, 72
    verts = [(0, 0, 0.0055)]
    edge = [0.0]
    for i in range(1, RINGS + 1):
        t = i / RINGS
        for j in range(SEG):
            th = 2 * math.pi * j / SEG
            rr = radius * R(th) * t
            h = 0.0015 + 0.0040 * math.exp(-(t / 0.4) ** 2)
            if t > 0.85:
                h *= max(0.0, math.cos((t - 0.85) / 0.15 * math.pi / 2)) ** 0.7
            verts.append((rr * math.cos(th), rr * math.sin(th), h))
            edge.append(t)
    faces = [(0, 1 + j, 1 + (j + 1) % SEG) for j in range(SEG)]
    for i in range(RINGS - 1):
        for j in range(SEG):
            a = 1 + i * SEG + j; b = 1 + i * SEG + (j + 1) % SEG
            faces.append((a, a + SEG, b + SEG, b))
    outer = [1 + (RINGS - 1) * SEG + j for j in range(SEG)]
    faces.append(tuple(reversed(outer)))
    ob = T.mesh_obj(name, verts, faces)
    at = ob.data.attributes.new('edge', 'FLOAT', 'POINT')
    for k, v in enumerate(edge):
        at.data[k].value = v
    return ob, R


def egg_white_mat(land, seed):
    t = T.NT("EggWhite")
    e = t.attr('edge')
    co = t.coord('Object')
    cook = t.value([(1, 0.0), (land, 0.0), (land + 40, 0.3), (land + 150, 0.85), (land + 220, 1.0)])
    crisp = t.value([(1, 0.0), (land + 90, 0.0), (F_END, 1.0)])
    wob = t.noise(co, 60.0, 2.0, w=seed)
    e2 = t.math('ADD', e, t.math('MULTIPLY', t.math('SUBTRACT', wob, 0.5), 0.3))
    cooked = t.step(e2, t.math('SUBTRACT', 1.08, t.math('MULTIPLY', cook, 1.25)))
    raw = (0.46, 0.48, 0.52)
    white = (0.99, 0.95, 0.84)
    # swirl contour lines like the reference
    sw = t.math('SINE', t.math('MULTIPLY', t.math('ADD', e, t.math('MULTIPLY', wob, 0.35)), 46.0))
    white_l = t.mix(t.math('MULTIPLY', t.step(sw, 0.86), 0.55), white, (0.86, 0.80, 0.66))
    c = t.mix(cooked, raw, white_l)
    # crispy golden lace at the rim
    lace = t.math('MULTIPLY', t.step(t.math('ADD', e, t.math('MULTIPLY', t.math('SUBTRACT', wob, 0.5), 0.12)), t.math('SUBTRACT', 1.0, t.math('MULTIPLY', crisp, 0.09))), crisp)
    c = t.mix(lace, c, (0.86, 0.58, 0.28))
    t.toon(c, spec=0.8, spec_edge=0.62, rough=0.18, shade=(0.72, 0.68, 0.82))
    return t.mat


def yolk_mat():
    t = T.NT("Yolk")
    t.toon((1.0, 0.62, 0.10), shade=(0.92, 0.62, 0.62), deep=(0.7, 0.4, 0.45), spec=1.0, spec_edge=0.45, rough=0.12, rim=0.5, hi=0.6)
    return t.mat


def shell_mat():
    t = T.NT("Shell")
    co = t.coord('Object')
    sp = t.math('MULTIPLY', t.math('LESS_THAN', t.voronoi(co, 260.0), 0.06), 0.6)
    c = t.mix(sp, (0.93, 0.80, 0.64), (0.75, 0.56, 0.40))
    t.toon(c, spec=0.4, spec_edge=0.7)
    return t.mat


BLACK = T.flat_mat("FaceInk", (0.12, 0.05, 0.03))
BLUSH = T.flat_mat("Blush", (1.0, 0.45, 0.32))
SHELL = shell_mat()
YOLK = yolk_mat()
SHELL_IN = T.toon_mat("ShellIn", (0.97, 0.95, 0.9))


def face_on_yolk(yolk, f_on, mood):
    """small cute face on the yolk, like the reference."""
    R = 0.021
    objs = []
    def surf(dx, dy):
        z = math.sqrt(max(0.0, R * R - dx * dx - dy * dy))
        return (dx, dy, z)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.0021)
        e = T.active(); e.name = "Eye"
        e.location = surf(sx * 0.0058, -0.0035)
        e.scale = (0.8, 1.15, 0.6)
        e.data.materials.append(BLACK)
        e.parent = yolk
        objs.append(e)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.0028)
        b = T.active(); b.name = "Blush"
        b.location = surf(sx * 0.0105, -0.0075)
        b.scale = (1.3, 0.7, 0.4)
        b.data.materials.append(BLUSH)
        b.parent = yolk
        objs.append(b)
        # blink
        for bf in (f_on + 30, f_on + 30 + random.randint(90, 160)):
            if bf + 4 < F_END:
                T.key(e, 'scale', bf - 1, (0.8, 1.15, 0.6))
                T.key(e, 'scale', bf + 1, (0.9, 0.18, 0.6))
                T.key(e, 'scale', bf + 3, (0.8, 1.15, 0.6))
    # mouth: curve arc
    cu = bpy.data.curves.new("Mouth", 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.00055; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY')
    pts = []
    for i in range(9):
        u = i / 8 - 0.5
        dx = u * 0.007
        dy = -0.0085 + (0.0022 if mood == 'smile' else -0.0012) * (1 - (2 * u) ** 2) * -1
        if mood == 'o':
            a = 2 * math.pi * i / 8
            dx, dy = 0.0016 * math.cos(a), -0.0085 + 0.0016 * math.sin(a)
        x, y, z = surf(dx, dy)
        pts.append((x, y, z + 0.0002))
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    m = T.link(bpy.data.objects.new("Mouth", cu))
    m.data.materials.append(BLACK)
    m.parent = yolk
    objs.append(m)
    T.visible_between(objs, f_on)
    for o in objs:
        o.visible_shadow = False


EGGS = [((-0.050, 0.050), 0.050, 1.3, 'smile'), ((0.052, 0.055), 0.048, 4.1, 'smile'),
        ((-0.046, -0.050), 0.049, 2.7, 'o'), ((0.056, -0.046), 0.047, 6.2, 'smile')]
STARTS = [24, 66, 108, 150]
bubble_pts = []
for (c, rad, seed, mood), s0 in zip(EGGS, STARTS):
    land = s0 + 14
    # ---- whole egg comes in, taps, cracks
    eggz = 0.075
    halves = []
    for side in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.021)
        h = T.active(); h.name = "Shell"
        bm = bmesh.new(); bm.from_mesh(h.data)
        # elongate along x, zig-zag crack at x=0
        for v in bm.verts:
            v.co.x *= 1.3
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(side, 0, 0), clear_inner=True)
        for v in bm.verts:
            if abs(v.co.x) < 1e-5:
                ang = math.atan2(v.co.z, v.co.y)
                v.co.x = side * 0.0025 * (1 if int((ang + 4) * 5) % 2 else -1)
        bm.to_mesh(h.data); bm.free()
        bpy.ops.object.shade_smooth()
        h.data.materials.append(SHELL)
        h.data.materials.append(SHELL_IN)
        for p in h.data.polygons:
            pass
        T.outline(h, 0.0009, even=False)
        halves.append((h, side))
    tgt = Vector((c[0], c[1], eggz))
    for h, side in halves:
        h.rotation_euler = (0, 0, math.radians(20))
        T.key(h, 'location', s0 - 22, (c[0] + 0.05, c[1] + 0.25, eggz + 0.12))
        T.key(h, 'location', s0 - 8, tuple(tgt))
        T.key(h, 'location', s0 - 4, tuple(tgt + Vector((0, 0, -0.012))))   # tap on the rim
        T.key(h, 'location', s0, tuple(tgt))
        T.key(h, 'rotation_euler', s0, (0, 0, math.radians(20)))
        off = Vector((side * 0.024 * math.cos(math.radians(20)), side * 0.024 * math.sin(math.radians(20)), 0.006))
        T.key(h, 'location', s0 + 6, tuple(tgt + off))
        T.key(h, 'rotation_euler', s0 + 6, (0, side * math.radians(-65), math.radians(20)))
        T.key(h, 'location', s0 + 22, tuple(tgt + off * 3 + Vector((0, 0.2, 0.15))))
        T.key(h, 'rotation_euler', s0 + 22, (0, side * math.radians(-110), math.radians(20)))
        T.visible_between([h], s0 - 22, s0 + 23)
    # ---- white + yolk
    w, R = egg_white_mesh("EggWhite", rad, seed)
    w.data.materials.append(egg_white_mat(land, seed))
    T.outline(w, 0.0011)
    w.location = (c[0], c[1], 0.0)
    T.key(w, 'location', s0 + 1, (c[0], c[1], eggz - 0.01))
    T.key(w, 'scale', s0 + 1, (0.25, 0.25, 4.0))
    T.key(w, 'location', land - 4, (c[0], c[1], 0.0003))
    T.key(w, 'scale', land - 4, (0.55, 0.55, 2.0))
    T.key(w, 'scale', land + 2, (1.06, 1.06, 0.8))
    T.key(w, 'scale', land + 8, (0.98, 0.98, 1.05))
    T.key(w, 'scale', land + 14, (1.0, 1.0, 1.0))
    T.key(w, 'scale', F_END, (1.0, 1.0, 1.12))
    T.visible_between([w], s0 + 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.021)
    y = T.active(); y.name = "Yolk"
    bpy.ops.object.shade_smooth()
    y.data.materials.append(YOLK)
    T.outline(y, 0.0011)
    yz = 0.0045
    T.key(y, 'location', s0 + 3, (c[0], c[1], eggz - 0.012))
    T.key(y, 'location', land, (c[0], c[1], yz))
    for k, (dz, dxy) in enumerate([(0.62, 1.0), (0.42, 1.18), (0.74, 0.92), (0.55, 1.07), (0.66, 0.97), (0.61, 1.01), (0.62, 1.0)]):
        T.key(y, 'scale', land + k * 3, (dxy, dxy, dz))
    T.visible_between([y], s0 + 3)
    face_on_yolk(y, land + 30, mood)
    T.droplet_burst((c[0], c[1]), land - 2, n=9, speed=(0.35, 0.7), spread=0.35)
    for _ in range(26):
        th = random.uniform(0, 2 * math.pi)
        rr = rad * R(th) * random.uniform(1.0, 1.08)
        bubble_pts.append((c[0] + rr * math.cos(th), c[1] + rr * math.sin(th), 0.001, land))

# bubbles in the open oil
for _ in range(40):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(0.0, 0.115)
    x, yv = r * math.cos(a), r * math.sin(a)
    bubble_pts.append((x, yv, 0.0008, 1))
T.bubbles(bubble_pts, F_END, size=0.0022)

# sprinkle herbs + pepper at the end
def on_egg():
    (cx, cy), rad, *_ = random.choice(EGGS)
    a = random.uniform(0, 2 * math.pi); r = rad * math.sqrt(random.uniform(0.1, 0.8))
    return cx + r * math.cos(a), cy + r * math.sin(a)
def egg_z(x, y):
    for (cx, cy), rad, *_ in EGGS:
        d = math.hypot(x - cx, y - cy)
        if d < 0.02:
            return 0.0045 + 0.62 * math.sqrt(max(0, 0.021 ** 2 - d * d)) + 0.0006
    return 0.004
T.herb_bits(40, on_egg, 330, 380, zfn=egg_z)
T.herb_bits(55, on_egg, 335, 385, col=(0.08, 0.07, 0.06), size=(0.0013, 0.0011), name="Pepper", zfn=egg_z)

T.steam(cam, [(-0.04, 0.05, 0.03, 0.16, 0.22), (0.06, 0.0, 0.03, 0.14, 0.2)], F_END,
        strength_keys=[(1, 0.6), (200, 1.0), (F_END, 1.15)])
T.render_settings()

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
