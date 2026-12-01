import sys, os, math, random, bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import toon as T

F_END = 480
scn = T.reset(F_END, seed=41)
T.world_light(sun_dir=(-0.45, -0.55, 1.0))
T.ground()
T.backdrop(y=0.65, glow_center=(0.14, 0.12), glow_col=(0.42, 0.17, 0.08))
BT = -0.008                         # board top
TABLE = -0.03
T.board(center=(-0.09, 0.0), size=(0.30, 0.22), top=BT)
R = 0.036


# ------------------------------------------------------------------ materials
def peel_mat():
    t = T.NT("Peel")
    co = t.coord('Object')
    dimp = t.math('LESS_THAN', t.voronoi(co, 420.0), 0.12)
    c = t.mix(t.math('MULTIPLY', dimp, 0.5), (1.0, 0.56, 0.08), (0.9, 0.42, 0.04))
    t.toon(c, spec=0.9, spec_edge=0.55, rough=0.2, shade=(0.92, 0.6, 0.6), deep=(0.7, 0.38, 0.45), rim=0.45, hi=0.4)
    return t.mat


def flesh_mat():
    t = T.NT("OrangeFlesh")
    co = t.coord('Object')
    x, y, z = t.sep(co)
    rr = t.math('DIVIDE', t.vmath('LENGTH', t.vmath('MULTIPLY', co, (1, 1, 0))), R)
    ang = t.math('ARCTAN2', y, x)
    seg = t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SINE', t.math('MULTIPLY', ang, 5.0))), t.math('ADD', 0.05, t.math('MULTIPLY', t.math('SUBTRACT', 1.0, rr), 0.08)))
    sacs = t.math('LESS_THAN', t.voronoi(t.vmath('MULTIPLY', co, (1, 1, 1)), 300.0), 0.18)
    c = t.mix(t.math('MULTIPLY', sacs, 0.6), (1.0, 0.66, 0.16), (1.0, 0.82, 0.38))
    c = t.mix(seg, c, (1.0, 0.94, 0.78))
    c = t.mix(t.math('LESS_THAN', rr, 0.1), c, (1.0, 0.94, 0.78))
    c = t.mix(t.step(rr, 0.86), c, (1.0, 0.95, 0.82))
    c = t.mix(t.step(rr, 0.94), c, (0.98, 0.5, 0.06))
    t.toon(c, spec=0.8, spec_edge=0.6, rough=0.18, shade=(0.9, 0.65, 0.65))
    return t.mat


PEEL = peel_mat()
FLESH = flesh_mat()
LEAF = T.toon_mat("Leaf", (0.3, 0.62, 0.25), shade=(0.6, 0.7, 0.7))


def whole_orange(name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=R)
    o = T.active(); o.name = name
    o.scale = (1, 1, 0.94)
    bpy.ops.object.shade_smooth()
    T.assign(o, PEEL, 0.0012)
    bpy.ops.mesh.primitive_cone_add(vertices=5, radius1=0.004, radius2=0.0, depth=0.003, location=(0, 0, R * 0.95))
    st = T.active(); T.assign(st, LEAF, 0.0006); st.parent = o
    return o


def half_orange(name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=R)
    o = T.active(); o.name = name
    bm = bmesh.new(); bm.from_mesh(o.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True)
    cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    fill = bmesh.ops.edgeloop_fill(bm, edges=cut)
    for f in fill['faces']:
        f.material_index = 1
    bm.to_mesh(o.data); bm.free()
    for p in o.data.polygons:
        p.use_smooth = p.material_index == 0
    o.data.materials.append(PEEL)
    o.data.materials.append(FLESH)
    T.outline(o, 0.0012)
    return o


def roll(o, f0, f1, p0, p1):
    T.key(o, 'location', f0, p0)
    T.key(o, 'rotation_euler', f0, (0, 0, 0))
    dx = p1[0] - p0[0]
    T.key(o, 'location', f1, p1)
    T.key(o, 'rotation_euler', f1, (0, dx / R, 0))


ZO = BT + R * 0.94
A0, B0 = (-0.16, -0.01, ZO), (-0.04, 0.03, ZO)
oa = whole_orange("OrangeA")
ob = whole_orange("OrangeB")
roll(oa, 1, 30, (-0.55, -0.01, ZO), A0)
roll(ob, 6, 38, (-0.50, 0.03, ZO), B0)
# settle rotation to a pleasant pose (keep the final rotation)

knife = T.knife()
knife.rotation_euler = (0, 0, math.radians(90))
KREST = (0.05, -0.30, 0.25)
T.key(knife, 'location', 1, KREST)

halves = {}
def chop(o, c, f, tag):
    T.key(knife, 'location', f - 10, (c[0], c[1] + 0.02, BT + 0.12))
    T.key(knife, 'location', f - 2, (c[0], c[1] + 0.02, BT + 2 * R + 0.01))
    T.key(knife, 'location', f + 4, (c[0], c[1] - 0.01, BT + 0.001))
    T.key(knife, 'location', f + 12, (c[0], c[1] + 0.02, BT + 0.1))
    T.visible_between([o] + list(o.children), 1, f + 3)
    hs = []
    for side in (-1, 1):
        h = half_orange(f"Half{tag}{side}")
        # cut face toward the other half (local +z -> world -side*x)
        T.key(h, 'location', f + 3, (c[0] + side * 0.002, c[1], BT + R))
        T.key(h, 'rotation_euler', f + 3, (0, -side * math.pi / 2, 0))
        T.key(h, 'location', f + 14, (c[0] + side * 0.042, c[1], BT + R))
        T.key(h, 'rotation_euler', f + 14, (0, 0, 0))
        T.visible_between([h], f + 3)
        hs.append(h)
    T.droplet_burst((c[0], c[1]), f + 4, n=8, col=(1.0, 0.7, 0.2), speed=(0.3, 0.6), z0=BT + R)
    return hs

hA = chop(oa, A0, 56, "A")
hB = chop(ob, B0, 88, "B")
T.key(knife, 'location', 112, KREST)

# ------------------------------------------------------------------ glass + juice
GX, GY = 0.14, 0.03
GR, GH = 0.032, 0.11
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=GR, depth=GH, location=(GX, GY, TABLE + GH / 2), end_fill_type='NOTHING')
glass = T.active(); glass.name = "Glass"
bm = bmesh.new(); bm.from_mesh(glass.data)
bot = [v for v in bm.verts if v.co.z < 0]
for v in bot:
    v.co.x *= 0.88; v.co.y *= 0.88
bmesh.ops.contextual_create(bm, geom=[e for e in bm.edges if all(v.co.z < 0 for v in e.verts)])
bm.to_mesh(glass.data); bm.free()
bpy.ops.object.shade_smooth()
sol = glass.modifiers.new("thick", 'SOLIDIFY'); sol.thickness = 0.002
tg = T.NT("Glass")
gco = tg.coord('Object')
gx, gy, gz = tg.sep(gco)
gang = tg.math('ARCTAN2', gy, gx)
streak = tg.math('MULTIPLY', tg.math('LESS_THAN', tg.math('ABSOLUTE', tg.math('SUBTRACT', gang, -2.0)), 0.18), 1.0)
streak2 = tg.math('LESS_THAN', tg.math('ABSOLUTE', tg.math('SUBTRACT', gang, -1.55)), 0.06)
alpha = tg.math('ADD', 0.07, tg.math('MULTIPLY', tg.math('MAXIMUM', streak, streak2), 0.6))
tg.emit((0.92, 0.96, 1.0), 1.0, alpha)
tg.mat.surface_render_method = 'BLENDED'
glass.data.materials.append(tg.mat)
T.outline(glass, 0.0011)
glass.visible_shadow = False

JR = GR * 0.9
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.0, depth=1.0)
juice = T.active(); juice.name = "Juice"
for v in juice.data.vertices:
    v.co.z += 0.5        # origin at the bottom
    t_ = v.co.z
    f_ = 0.88 + 0.12 * t_
    v.co.x *= f_; v.co.y *= f_
juice.location = (GX, GY, TABLE + 0.004)
T.assign(juice, T.toon_mat("Juice", (1.0, 0.6, 0.1), spec=0.8, spec_edge=0.5, shade=(0.92, 0.62, 0.6), rim=0.4), 0.0)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type='NGON')
jtop = T.active(); jtop.name = "JuiceTop"
tt = T.NT("JuiceTop")
tco = tt.coord('Object')
foam = tt.step(tt.vmath('LENGTH', tt.vmath('MULTIPLY', tco, (1, 1, 0))), 0.78)
fz = tt.step(tt.noise(tco, 6.0, 2.0, w=tt.value([(1, 0), (F_END, 6)])), 0.6)
c = tt.mix(tt.math('MAXIMUM', foam, tt.math('MULTIPLY', fz, 0.5)), (1.0, 0.72, 0.25), (1.0, 0.9, 0.62))
tt.emit(c)
jtop.data.materials.append(tt.mat)
FILL_H = GH - 0.016


def set_fill(f, frac):
    h = max(0.0001, FILL_H * frac)
    r = JR * (0.88 + 0.12 * frac * FILL_H / 1.0)
    T.key(juice, 'scale', f, (JR, JR, h))
    rr = JR * (0.88 + 0.12 * frac)
    T.key(jtop, 'location', f, (GX, GY, TABLE + 0.004 + h + 0.0004))
    T.key(jtop, 'scale', f, (rr, rr, 1))


set_fill(1, 0.0)

# ------------------------------------------------------------------ squeezer press
press = T.link(bpy.data.objects.new("Press", None))
steel = T.toon_mat("Steel", (0.78, 0.8, 0.84), spec=0.9, spec_edge=0.45, rough=0.2, shade=(0.58, 0.6, 0.74))
red = T.toon_mat("PressGrip", (0.85, 0.18, 0.15), spec=0.6, shade=(0.8, 0.55, 0.65))
CUP_R = 0.04
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=CUP_R)
cup = T.active(); cup.name = "Cup"
bm = bmesh.new(); bm.from_mesh(cup.data)
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_outer=True)
bm.to_mesh(cup.data); bm.free()
bpy.ops.object.shade_smooth()
cs = cup.modifiers.new("thick", 'SOLIDIFY'); cs.thickness = 0.002
T.assign(cup, steel, 0.0011)
cup.parent = press
bpy.ops.mesh.primitive_cube_add(size=1)
arm1 = T.active(); arm1.scale = (0.15, 0.016, 0.006); arm1.location = (CUP_R + 0.075, 0, 0.0)
T.assign(arm1, steel, 0.0011); arm1.parent = press
bpy.ops.mesh.primitive_cube_add(size=1)
g1 = T.active(); g1.scale = (0.08, 0.02, 0.01); g1.location = (CUP_R + 0.11, 0, 0.0)
T.assign(g1, red, 0.0011); g1.parent = press
hinge = T.link(bpy.data.objects.new("PressHinge", None))
hinge.parent = press
hinge.location = (CUP_R + 0.004, 0, 0.004)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=CUP_R * 0.92)
dome = T.active(); dome.name = "Dome"
bm = bmesh.new(); bm.from_mesh(dome.data)
geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
bm.to_mesh(dome.data); bm.free()
bpy.ops.object.shade_smooth()
dome.location = (-CUP_R - 0.004, 0, 0.0)
T.assign(dome, steel, 0.0011)
dome.parent = hinge
bpy.ops.mesh.primitive_cube_add(size=1)
arm2 = T.active(); arm2.scale = (0.15, 0.016, 0.006); arm2.location = (0.07, 0, 0.012)
T.assign(arm2, steel, 0.0011); arm2.parent = hinge
bpy.ops.mesh.primitive_cube_add(size=1)
g2 = T.active(); g2.scale = (0.08, 0.02, 0.01); g2.location = (0.105, 0, 0.012)
T.assign(g2, red, 0.0011); g2.parent = hinge

PZ = TABLE + GH + 0.055
PIN = (GX, GY, PZ)
POUT = (GX + 0.45, GY + 0.1, PZ + 0.1)
OPEN = math.radians(115)
T.key(press, 'location', 1, POUT)
T.key(hinge, 'rotation_euler', 1, (0, OPEN, 0))
T.key(press, 'location', 105, POUT)
T.key(press, 'location', 124, PIN)

# juice stream
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1.0, depth=1.0)
stream = T.active(); stream.name = "Stream"
for v in stream.data.vertices:
    v.co.z -= 0.5   # origin at top
T.assign(stream, T.toon_mat("StreamMat", (1.0, 0.62, 0.12), spec=0.8, spec_edge=0.5, rim=0.5), 0.0007)
STREAM_TOP = PZ - CUP_R
stream.location = (GX, GY, STREAM_TOP)
T.key(stream, 'scale', 1, (0, 0, 0.01))

DISCARD = [(-0.22, 0.12), (-0.17, 0.14), (-0.12, 0.13)]
order = [hA[1], hA[0], hB[1]]
fill = 0.0
S0 = 130
for i, h in enumerate(order):
    S = S0 + i * 75
    p0 = Vector(h.location)  # resting on the board (cut face up)
    T.key(h, 'location', S, tuple(p0))
    T.key(h, 'rotation_euler', S, (0, 0, 0))
    T.key(h, 'scale', S, (1, 1, 1))
    mid = (p0 + Vector(PIN)) / 2 + Vector((0, 0, 0.14))
    T.key(h, 'location', S + 8, tuple(mid))
    T.key(h, 'location', S + 14, (GX, GY, PZ + 0.05))
    T.key(h, 'rotation_euler', S + 14, (math.pi, 0, 0))
    T.key(h, 'location', S + 18, (GX, GY, PZ + 0.002))
    T.key(hinge, 'rotation_euler', S + 20, (0, OPEN, 0))
    T.key(hinge, 'rotation_euler', S + 30, (0, math.radians(6), 0))
    T.key(h, 'scale', S + 24, (1, 1, 1))
    T.key(h, 'scale', S + 32, (1.12, 1.12, 0.32))
    T.key(h, 'location', S + 32, (GX, GY, PZ - 0.006))
    T.key(hinge, 'rotation_euler', S + 34, (0, math.radians(2), 0))
    # stream
    T.key(stream, 'scale', S + 27, (0.0, 0.0, 0.01))
    target = fill + 0.28
    for k, f in enumerate(range(S + 28, S + 54, 2)):
        frac = fill + (target - fill) * (f - S - 28) / 26
        surf = TABLE + 0.004 + FILL_H * frac
        w = 0.0032 * random.uniform(0.8, 1.15)
        T.key(stream, 'scale', f, (w, w, STREAM_TOP - surf))
        set_fill(f, frac)
    T.key(stream, 'scale', S + 56, (0.0, 0.0, 0.01))
    fill = target
    set_fill(S + 56, fill)
    T.droplet_burst((GX, GY), S + 30, n=6, col=(1.0, 0.7, 0.2), speed=(0.25, 0.45), z0=TABLE + 0.004 + FILL_H * (fill - 0.2), spread=0.15)
    T.key(hinge, 'rotation_euler', S + 56, (0, math.radians(2), 0))
    T.key(hinge, 'rotation_euler', S + 64, (0, OPEN, 0))
    # squashed peel hops out to a little pile
    dx, dy = DISCARD[i]
    T.key(h, 'location', S + 62, (GX, GY, PZ - 0.006))
    T.key(h, 'location', S + 68, ((GX + dx) / 2, (GY + dy) / 2, PZ + 0.12))
    T.key(h, 'location', S + 74, (dx, dy, BT + 0.01))
    T.key(h, 'rotation_euler', S + 74, (math.pi + 0.5, 0.3, 1.0))

T.key(press, 'location', S0 + 3 * 75, PIN)
T.key(press, 'location', S0 + 3 * 75 + 18, POUT)

# straw + orange wheel garnish
FS = 380
straw = T.link(bpy.data.objects.new("Straw", None))
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.0035, depth=0.2)
sc = T.active()
ts = T.NT("Straw")
sz = T.NT  # noqa
zz = ts.sep(ts.coord('Object'))[2]
band = ts.step(ts.math('SINE', ts.math('MULTIPLY', zz, 160.0)), 0.0)
ts.toon(ts.mix(band, (0.98, 0.98, 0.96), (0.9, 0.2, 0.22)), spec=0.6, spec_edge=0.6)
T.assign(sc, ts.mat, 0.0008)
sc.parent = straw
sc.location = (0, 0, 0.1)
T.key(straw, 'location', FS, (GX - 0.01, GY, TABLE + 0.45))
T.key(straw, 'rotation_euler', FS, (0, math.radians(-14), 0))
T.key(straw, 'location', FS + 12, (GX - 0.01, GY, TABLE + 0.006))
T.key(straw, 'rotation_euler', FS + 12, (0, math.radians(-14), 0))
T.key(straw, 'rotation_euler', FS + 16, (0, math.radians(-17), 0))
T.key(straw, 'rotation_euler', FS + 20, (0, math.radians(-14), 0))

bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=R * 0.95, depth=0.008)
wheel = T.active(); wheel.name = "Wheel"
wheel.data.materials.append(FLESH)
wheel.data.materials.append(PEEL)
for p in wheel.data.polygons:
    p.material_index = 0 if abs(p.normal.z) > 0.5 else 1
T.outline(wheel, 0.001)
FW = 404
T.key(wheel, 'location', FW, (GX + 0.3, GY - 0.05, TABLE + GH + 0.1))
T.key(wheel, 'rotation_euler', FW, (math.radians(90), 0, math.radians(60)))
T.key(wheel, 'location', FW + 14, (GX + GR + 0.004, GY, TABLE + GH - 0.010))
T.key(wheel, 'rotation_euler', FW + 14, (math.radians(90), 0, math.radians(12)))

cam = T.camera("Cam", [(1, (0.10, -0.44, 0.23)), (300, (0.13, -0.40, 0.22)), (F_END, (0.17, -0.33, 0.18))],
               [(1, (-0.02, 0.0, 0.03)), (300, (0.03, 0.01, 0.04)), (F_END, (0.10, 0.02, 0.05))], lens=38)
scn.camera = cam
T.sparkles([(GX + random.uniform(-0.07, 0.07), GY + random.uniform(-0.05, 0.02), TABLE + random.uniform(0.04, 0.16),
             random.randint(420, 440)) for _ in range(9)], F_END, cam=cam)
T.render_settings()
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
