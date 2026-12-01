import sys, os, math, random, bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import toon as T

F_END = 576        # 24 s
CUT = 336          # cut to cutting board at 14 s
scn = T.reset(F_END, seed=31)
T.world_light(sun_dir=(-0.5, 0.45, 1.0))
T.ground()
T.pan(handle_angle=192)
T.fire_ring(seed=6.0)

HT = 0.024  # steak thickness


def outline_pts(seed):
    pts = []
    N = 72
    for i in range(N):
        a = 2 * math.pi * i / N
        rx, ry = 0.085, 0.058
        wob = 1 + 0.06 * math.sin(3 * a + seed) + 0.04 * math.sin(5 * a + seed * 2)
        # flatter side for the fat cap (+y)
        y = ry * math.sin(a) * wob
        if y > 0:
            y *= 0.92
        pts.append((rx * math.cos(a) * wob, y))
    return pts


def steak_mesh(name, pts, x_range=None):
    verts = [(x, y, -HT / 2) for x, y in pts] + [(x, y, HT / 2) for x, y in pts]
    N = len(pts)
    faces = [tuple(reversed(range(N))), tuple(range(N, 2 * N))]
    for i in range(N):
        j = (i + 1) % N
        faces.append((i, j, N + j, N + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    if x_range:
        x0, x1 = x_range
        for (pc, pn) in (((x0, 0, 0), (-1, 0, 0)), ((x1, 0, 0), (1, 0, 0))):
            if pc[0] is None:
                continue
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=pc, plane_no=pn, clear_outer=True)
            cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
            if cut_edges:
                f = bmesh.ops.edgeloop_fill(bm, edges=cut_edges)
                for fc in f['faces']:
                    fc.material_index = 1
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = False
    o = T.link(bpy.data.objects.new(name, me))
    bv = o.modifiers.new("bev", 'BEVEL'); bv.width = 0.003; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o


def steak_mat(cook_a, cook_b, seared_both=False):
    """local -Z side = side A (down first), +Z = side B"""
    t = T.NT("Steak")
    co = t.coord('Object')
    x, y, z = t.sep(co)
    zr = t.math('DIVIDE', z, HT / 2)
    nz = t.noise(co, 50.0, 3.0)
    ca = t.value(cook_a) if not seared_both else 2.0
    cb = t.value(cook_b) if not seared_both else 2.0
    # fat cap along +y edge + marbling
    fatline = t.math('ADD', 0.040, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(co, 20.0), 0.5), 0.02))
    fat = t.step(y, fatline)
    marble = t.step(t.noise(t.vmath('MULTIPLY', co, (1.0, 2.5, 1.0)), 35.0, 4.0, dist=1.5), 0.68)
    raw = t.mix(t.mrange(nz, 0.3, 0.7), (0.78, 0.14, 0.16), (0.86, 0.22, 0.22))
    raw = t.mix(t.math('MULTIPLY', marble, 0.8), raw, (0.96, 0.78, 0.76))
    raw = t.mix(fat, raw, (0.97, 0.90, 0.78))
    sear_c = t.mix(t.mrange(nz, 0.3, 0.7), (0.36, 0.16, 0.07), (0.50, 0.25, 0.11))
    sear_c = t.mix(t.math('MULTIPLY', fat, 0.8), sear_c, (0.82, 0.56, 0.28))
    # criss-cross dark crust marks
    d1 = t.step(t.math('SINE', t.math('MULTIPLY', t.math('ADD', x, y), 95.0)), 0.88)
    d2 = t.step(t.math('SINE', t.math('MULTIPLY', t.math('SUBTRACT', x, y), 95.0)), 0.9)
    sear_c = t.mix(t.math('MULTIPLY', t.math('MAXIMUM', d1, d2), 0.85), sear_c, (0.2, 0.08, 0.03))
    mA = t.math('MULTIPLY', t.step(t.math('ADD', t.math('MULTIPLY', zr, -1.0), t.math('MULTIPLY', nz, 0.3)), t.math('SUBTRACT', 0.95, t.math('MULTIPLY', ca, 0.6))), t.step(ca, 0.03))
    mB = t.math('MULTIPLY', t.step(t.math('ADD', zr, t.math('MULTIPLY', nz, 0.3)), t.math('SUBTRACT', 0.95, t.math('MULTIPLY', cb, 0.6))), t.step(cb, 0.03))
    c = t.mix(t.math('MAXIMUM', mA, mB), raw, sear_c)
    t.toon(c, spec=0.9, spec_edge=0.6, rough=0.18, shade=(0.72, 0.6, 0.7), deep=(0.5, 0.38, 0.5), rim=0.3)
    return t.mat


def interior_mat():
    t = T.NT("SteakInside")
    co = t.coord('Object')
    x, y, z = t.sep(co)
    zr = t.math('ABSOLUTE', t.math('DIVIDE', z, HT / 2))
    nz = t.noise(co, 60.0, 2.0)
    zr = t.math('ADD', zr, t.math('MULTIPLY', t.math('SUBTRACT', nz, 0.5), 0.12))
    c = t.mix(t.step(zr, 0.55), (0.92, 0.42, 0.44), (0.72, 0.42, 0.36))
    c = t.mix(t.math('LESS_THAN', zr, 0.3), c, (0.88, 0.30, 0.34))
    c = t.mix(t.step(zr, 0.82), c, (0.38, 0.17, 0.07))
    fatline = t.math('ADD', 0.040, t.math('MULTIPLY', t.math('SUBTRACT', t.noise(co, 20.0), 0.5), 0.02))
    c = t.mix(t.step(y, fatline), c, (0.96, 0.88, 0.74))
    t.toon(c, spec=0.6, spec_edge=0.7, rough=0.2, shade=(0.75, 0.62, 0.72))
    return t.mat


PTS = outline_pts(1.0)
# ================================================================ PAN PART
steak = steak_mesh("Steak", PTS)
steak.rotation_euler = (0, 0, math.radians(-8))
FLIP = 196
steak.data.materials.append(steak_mat([(1, 0.0), (14, 0.1), (FLIP, 1.0)], [(1, 0.0), (FLIP + 4, 0.05), (CUT, 0.9)]))
T.outline(steak, 0.0013)
REST_Z = HT / 2 + 0.0005
T.key(steak, 'location', 1, (0.0, 0.0, 0.25))
T.key(steak, 'location', 12, (0.0, 0.0, REST_Z))
T.key(steak, 'scale', 12, (1.04, 1.04, 0.85))
T.key(steak, 'scale', 17, (1.0, 1.0, 1.0))
T.droplet_burst((0.0, 0.0), 12, n=16, speed=(0.4, 0.9), spread=0.5)

# salt and pepper
def on_steak():
    a = random.uniform(0, 2 * math.pi); r = math.sqrt(random.uniform(0, 1))
    return 0.075 * r * math.cos(a), 0.05 * r * math.sin(a)
T.herb_bits(60, on_steak, 24, 70, col=(0.97, 0.97, 0.97), size=(0.0016, 0.0014), name="Salt", zfn=lambda x, y: HT + 0.0006)
T.herb_bits(60, on_steak, 30, 76, col=(0.08, 0.07, 0.06), size=(0.0014, 0.0012), name="Pepper", zfn=lambda x, y: HT + 0.0006)
# seasoning disappears when the steak is flipped
for o in [o for o in scn.objects if o.name.startswith(("Salt", "Pepper"))]:
    o.hide_render = True
    o.keyframe_insert('hide_render', frame=FLIP + 4)

# tongs flip
tg, arms = T.tongs()
REST = Vector((0.36, 0.22, 0.22))
T.key(tg, 'location', 1, tuple(REST))
T.key(tg, 'rotation_euler', 1, (0, math.radians(-25), 0))
T.tongs_open(arms, 1, 0.03)
T.key(tg, 'location', FLIP - 16, tuple(REST))
grip = Vector((0.062, 0.0, REST_Z))
T.key(tg, 'location', FLIP - 6, tuple(grip + Vector((0, 0, 0.03))))
T.key(tg, 'rotation_euler', FLIP - 6, (0, math.radians(-25), 0))
T.tongs_open(arms, FLIP - 6, 0.03)
T.key(tg, 'location', FLIP - 2, tuple(grip))
T.tongs_open(arms, FLIP - 2, HT / 2)
T.key(steak, 'location', FLIP - 2, (0, 0, REST_Z))
T.key(steak, 'rotation_euler', FLIP - 2, (0, 0, math.radians(-8)))
T.key(steak, 'location', FLIP + 4, (0, 0, REST_Z + 0.07))
T.key(steak, 'rotation_euler', FLIP + 4, (math.pi / 2, 0, math.radians(-8)))
T.key(tg, 'location', FLIP + 4, tuple(grip + Vector((0, 0, 0.07))))
T.key(tg, 'rotation_euler', FLIP + 4, (math.pi / 2, math.radians(-25), 0))
T.key(steak, 'location', FLIP + 10, (0, 0, REST_Z))
T.key(steak, 'rotation_euler', FLIP + 10, (math.pi, 0, math.radians(-8)))
T.key(tg, 'location', FLIP + 10, tuple(grip))
T.key(tg, 'rotation_euler', FLIP + 10, (math.pi, math.radians(-25), 0))
T.tongs_open(arms, FLIP + 10, HT / 2)
T.tongs_open(arms, FLIP + 13, 0.03)
T.key(tg, 'location', FLIP + 26, tuple(REST))
T.key(tg, 'rotation_euler', FLIP + 26, (math.pi, math.radians(-25), 0))
T.droplet_burst((0.0, 0.0), FLIP + 10, n=14, speed=(0.4, 0.8), spread=0.45)

# butter, garlic, rosemary
BUTTER_F = 236
bpy.ops.mesh.primitive_cube_add(size=1)
bt = T.active(); bt.name = "Butter"
bt.scale = (0.03, 0.022, 0.012)
bv = bt.modifiers.new("bev", 'BEVEL'); bv.width = 0.003; bv.segments = 2
T.assign(bt, T.toon_mat("ButterMat", (1.0, 0.88, 0.45), spec=0.7, spec_edge=0.6, shade=(0.85, 0.7, 0.72)), 0.001)
T.key(bt, 'location', BUTTER_F, (-0.095, 0.0, 0.2))
T.key(bt, 'location', BUTTER_F + 9, (-0.095, 0.0, 0.006))
T.key(bt, 'scale', BUTTER_F + 9, (0.03, 0.022, 0.012))
T.key(bt, 'scale', BUTTER_F + 60, (0.012, 0.009, 0.002))
T.visible_between([bt], BUTTER_F, BUTTER_F + 62)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type='NGON', location=(-0.09, 0.0, 0.0012))
foam = T.active(); foam.name = "Foam"
tf = T.NT("Foam")
fco = tf.coord('Object')
fz = tf.noise(fco, 7.0, 2.0, w=tf.value([(1, 0), (F_END, 5)]))
fc = tf.mix(tf.step(fz, 0.55), (0.98, 0.82, 0.42), (1.0, 0.93, 0.7))
rr = tf.vmath('LENGTH', tf.vmath('MULTIPLY', fco, (1, 1, 0)))
tf.emit(fc, 1.0, tf.math('LESS_THAN', tf.math('ADD', rr, tf.math('MULTIPLY', fz, 0.25)), 0.95))
foam.data.materials.append(tf.mat)
foam.scale = (0.0, 0.0, 1)
T.key(foam, 'scale', BUTTER_F + 9, (0.0, 0.0, 1))
T.key(foam, 'scale', BUTTER_F + 60, (0.045, 0.075, 1))
T.key(foam, 'scale', CUT, (0.05, 0.085, 1))
T.bubbles([(-0.09 + random.uniform(-0.03, 0.03), random.uniform(-0.06, 0.06), 0.002, BUTTER_F + 15) for _ in range(40)], CUT, size=0.0024)

garlic_mat = T.toon_mat("Garlic", (0.98, 0.94, 0.82), spec=0.4)
for i, (gx, gy) in enumerate([(0.07, -0.07), (0.09, 0.055)]):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.012)
    g = T.active(); g.name = "Garlic"
    g.scale = (1.4, 0.85, 0.75)
    bpy.ops.object.shade_smooth()
    T.assign(g, garlic_mat, 0.001)
    f = BUTTER_F + 14 + i * 6
    T.key(g, 'location', f, (gx, gy, 0.2))
    T.key(g, 'location', f + 9, (gx, gy, 0.008))
    T.visible_between([g], f)

# rosemary sprig: stem + needles
rose_mat = T.toon_mat("Rosemary", (0.28, 0.48, 0.25), shade=(0.6, 0.7, 0.7))
stem_mat = T.toon_mat("RoseStem", (0.42, 0.36, 0.2))
sprig = T.link(bpy.data.objects.new("Sprig", None))
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0015, depth=0.1)
st = T.active(); st.rotation_euler = (0, math.radians(90), 0); T.assign(st, stem_mat, 0.0007); st.parent = sprig
for k in range(26):
    bpy.ops.mesh.primitive_cube_add(size=1)
    nd = T.active(); nd.scale = (0.0016, 0.012, 0.0012)
    xk = -0.045 + k * 0.0036
    side = 1 if k % 2 else -1
    nd.location = (xk, side * 0.006, 0.001)
    nd.rotation_euler = (0, 0, side * math.radians(35))
    T.assign(nd, rose_mat, 0.0006)
    nd.parent = sprig
SF = BUTTER_F + 26
T.key(sprig, 'location', SF, (-0.02, -0.09, 0.2))
T.key(sprig, 'rotation_euler', SF, (0.4, 0.2, math.radians(10)))
T.key(sprig, 'location', SF + 10, (-0.01, -0.075, 0.004))
T.key(sprig, 'rotation_euler', SF + 10, (0, 0, math.radians(-12)))
T.visible_between([sprig] + list(sprig.children), SF)

pan_objs = [o for o in scn.objects]
pts = []
for _ in range(70):
    a = random.uniform(0, 2 * math.pi)
    rx, ry = 0.09 * random.uniform(1.0, 1.15), 0.062 * random.uniform(1.0, 1.15)
    pts.append((rx * math.cos(a), ry * math.sin(a), 0.001, 12))
for _ in range(30):
    a = random.uniform(0, 2 * math.pi); r = random.uniform(0.09, 0.115)
    pts.append((r * math.cos(a), r * math.sin(a), 0.001, 12))
T.bubbles(pts, CUT, size=0.0024)
for f in range(40, CUT - 20, 34):
    T.droplet_burst((random.uniform(-0.08, 0.08), random.uniform(-0.06, 0.06)), f, n=4, speed=(0.3, 0.6))

cam1 = T.camera("CamPan", [(1, (0.0, -0.15, 0.60)), (CUT, (0.02, -0.12, 0.50))],
                [(1, (0, 0, 0)), (CUT, (0, 0, 0))], lens=40)
T.steam(cam1, [(-0.04, 0.03, 0.03, 0.16, 0.22), (0.05, -0.01, 0.03, 0.14, 0.2)], CUT,
        strength_keys=[(1, 0.6), (150, 0.9), (CUT, 1.0)])
pan_set = list(scn.objects)

# ================================================================ BOARD PART (offset in world)
OX = 3.0
T.SUN_DIR = Vector((0.55, -0.45, 1.0)).normalized()
g2 = T.ground(); g2.location.x = OX
board_root = T.link(bpy.data.objects.new("BoardSet", None))
board_root.location = (OX, 0, 0)
bpy.ops.mesh.primitive_cube_add(size=1)
bd = T.active(); bd.name = "Board"
bd.scale = (0.36, 0.24, 0.022)
bd.location = (OX, 0.0, -0.011 - 0.03 + 0.022)
bvb = bd.modifiers.new("bev", 'BEVEL'); bvb.width = 0.008; bvb.segments = 3
tw = T.NT("Wood")
wco = tw.coord('Object')
wv = tw.n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y')
wv.inputs['Scale'].default_value = 3.0
wv.inputs['Distortion'].default_value = 6.0
wv.inputs['Detail'].default_value = 2.0
tw.l(wco, wv.inputs['Vector'])
wc = tw.mix(tw.step(wv.outputs['Fac'], 0.6), (0.72, 0.46, 0.26), (0.62, 0.38, 0.2))
tw.toon(wc, shade=(0.7, 0.6, 0.7))
T.assign(bd, tw.mat, 0.0016)
BOARD_TOP = -0.03 + 0.022

NS = 7
xs = [-0.085 + 0.17 * k / NS for k in range(NS + 1)]
xs[0], xs[-1] = -0.2, 0.2
slices = []
sm = steak_mat([(1, 1)], [(1, 1)], seared_both=True)
im = interior_mat()
for k in range(NS):
    o = steak_mesh(f"Slice{k}", PTS, (xs[k] if k > 0 else None, xs[k + 1] if k < NS - 1 else None))
    o.data.materials.append(sm)
    o.data.materials.append(im)
    T.outline(o, 0.0012)
    cx = (max(xs[k], -0.088) + min(xs[k + 1], 0.088)) / 2
    for v in o.data.vertices:
        v.co.x -= cx
    o.location = (OX + cx, 0.0, BOARD_TOP + HT / 2)
    o["cx"] = cx
    slices.append(o)

# knife
knife = T.link(bpy.data.objects.new("Knife", None))
blade_pts = [(0, 0), (0.17, 0.0), (0.19, 0.012), (0.17, 0.034), (0, 0.036)]
bm_verts = [(x, 0.0, z) for x, z in blade_pts] + [(x, 0.0012, z) for x, z in blade_pts]
n = len(blade_pts)
bfaces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
blade = T.mesh_obj("Blade", bm_verts, bfaces, smooth=False)
T.assign(blade, T.toon_mat("Blade", (0.78, 0.8, 0.84), spec=1.0, spec_edge=0.4, rough=0.25, shade=(0.6, 0.62, 0.75)), 0.0009)
blade.parent = knife
blade.location = (-0.19, -0.0006, 0)
bpy.ops.mesh.primitive_cube_add(size=1)
hd = T.active(); hd.scale = (0.11, 0.014, 0.024); hd.location = (0.055, 0, 0.022)
bvh = hd.modifiers.new("bev", 'BEVEL'); bvh.width = 0.005; bvh.segments = 3
T.assign(hd, T.toon_mat("KnifeHandle", (0.16, 0.10, 0.07), spec=0.5), 0.001)
hd.parent = knife
knife.rotation_euler = (0, 0, math.radians(90))   # blade runs along y, cutting plane = x const

KF = CUT + 30
T.key(knife, 'location', CUT, (OX + 0.3, 0.02, BOARD_TOP + 0.12))
for k in range(NS - 1, 0, -1):
    cx = OX + xs[k]
    f = KF + (NS - 1 - k) * 26
    T.key(knife, 'location', f, (cx, 0.04, BOARD_TOP + HT + 0.03))
    T.key(knife, 'location', f + 8, (cx, -0.01, BOARD_TOP + HT * 0.5))
    T.key(knife, 'location', f + 14, (cx, 0.03, BOARD_TOP + 0.001))
    T.key(knife, 'location', f + 20, (cx, 0.04, BOARD_TOP + HT + 0.03))
    # everything right of the cut slides over, opening a gap that shows the pink inside
    for j in range(k, NS):
        sl = slices[j]
        T.key(sl, 'location', f + 13, (OX + sl["cx"] + sl.get("off", 0.0), 0, BOARD_TOP + HT / 2))
        sl["off"] = sl.get("off", 0.0) + 0.011
        T.key(sl, 'location', f + 21, (OX + sl["cx"] + sl["off"], 0, BOARD_TOP + HT / 2))
    sl = slices[k]
    T.key(sl, 'rotation_euler', f + 13, (0, 0, 0))
    T.key(sl, 'rotation_euler', f + 21, (0, math.radians(-10), 0))
fe = KF + (NS - 1) * 26
T.key(knife, 'location', fe + 16, (OX + 0.32, 0.12, BOARD_TOP + 0.14))
# flaky salt & rosemary garnish on the board
def on_slice():
    sl = random.choice(slices)
    return OX + sl['cx'] + sl.get('off', 0.0) + random.uniform(-0.006, 0.006), random.uniform(-0.035, 0.035)
T.herb_bits(30, on_slice, fe + 10, fe + 40,
            col=(0.98, 0.98, 0.98), size=(0.002, 0.0016), name="Flake", zfn=lambda x, y: BOARD_TOP + HT + 0.004)

cam2 = T.camera("CamBoard", [(CUT, (OX + 0.20, -0.32, 0.30)), (F_END, (OX + 0.14, -0.27, 0.24))],
                [(CUT, (OX + 0.01, 0.0, BOARD_TOP)), (F_END, (OX + 0.03, 0.0, BOARD_TOP))], lens=42)
board_set = [o for o in scn.objects if o not in pan_set]

# camera cut
scn.camera = cam1
m1 = scn.timeline_markers.new("pan", frame=1); m1.camera = cam1
m2 = scn.timeline_markers.new("board", frame=CUT); m2.camera = cam2
T.render_settings()
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
