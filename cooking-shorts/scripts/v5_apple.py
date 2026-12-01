import sys, os, math, random, bpy, bmesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import toon as T

F_END = 480
scn = T.reset(F_END, seed=51)
T.world_light(sun_dir=(-0.45, -0.55, 1.0))
T.ground()
T.backdrop(y=0.6, glow_center=(0.0, 0.10), glow_col=(0.40, 0.16, 0.10))
BT = -0.008
T.board(center=(0.02, 0.0), size=(0.34, 0.24), top=BT)
R = 0.042
N_TURNS = 5
P0, P1 = 36, 246          # peeling window


def apple_mesh(name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=R)
    o = T.active(); o.name = name
    for v in o.data.vertices:
        p = v.co
        r = p.length
        phi = math.acos(max(-1, min(1, p.z / r)))
        k = 1 + 0.07 * math.cos(phi)            # a bit wider at the shoulders
        p.x *= k; p.y *= k
        p.z *= 0.9
        if phi < 0.45:
            p.z -= 0.013 * (1 - phi / 0.45) ** 2
        if phi > math.pi - 0.4:
            p.z += 0.007 * (1 - (math.pi - phi) / 0.4) ** 2
    o.data.update()
    bpy.ops.object.shade_smooth()
    return o


def apple_mat(peel_p, name="Apple"):
    t = T.NT(name)
    co = t.coord('Object')
    x, y, z = t.sep(co)
    rlen = t.vmath('LENGTH', co)
    phi = t.math('DIVIDE', t.math('ARCCOSINE', t.math('DIVIDE', z, t.math('MAXIMUM', rlen, 1e-5))), math.pi)
    phin = t.mrange(phi, 0.10, 0.93)
    u = t.math('FRACT', t.math('DIVIDE', t.math('ARCTAN2', y, x), -2 * math.pi))
    p = t.value(peel_p) if isinstance(peel_p, list) else peel_p
    pN = t.math('MULTIPLY', p, N_TURNS)
    k = t.math('FLOOR', t.math('SUBTRACT', pN, u))
    s_latest = t.math('DIVIDE', t.math('ADD', k, u), N_TURNS)
    started = t.math('GREATER_THAN', t.math('ADD', pN, 0.0001), u)
    peeled = t.math('MULTIPLY', started, t.math('LESS_THAN', phin, t.math('ADD', s_latest, 0.5 / N_TURNS)))
    peeled = t.math('MAXIMUM', peeled, t.step(p, 0.999))
    peeled = t.math('MULTIPLY', peeled, t.step(phi, 0.06))
    streak = t.noise(t.vmath('MULTIPLY', co, (7.0, 7.0, 1.2)), 30.0, 3.0)
    skin = t.mix(t.step(streak, 0.6), (0.85, 0.12, 0.13), (0.93, 0.42, 0.18))
    skin = t.mix(t.math('LESS_THAN', phi, 0.12), skin, (0.75, 0.6, 0.18))
    fib = t.noise(t.vmath('MULTIPLY', co, (1.0, 1.0, 0.25)), 120.0, 2.0)
    flesh = t.mix(t.step(fib, 0.62), (0.99, 0.94, 0.72), (0.96, 0.88, 0.6))
    c = t.mix(peeled, skin, flesh)
    sp = t.math('SUBTRACT', 1.0, t.math('MULTIPLY', peeled, 0.55))
    t.toon(c, spec=1.0, spec_edge=0.5, rough=0.16, shade=(0.85, 0.62, 0.7), deep=(0.6, 0.4, 0.5), rim=0.4, hi=0.4)
    return t.mat


def cut_mat():
    t = T.NT("AppleCut")
    co = t.coord('Object')
    x, y, z = t.sep(co)
    rr = t.math('DIVIDE', t.vmath('LENGTH', t.vmath('MULTIPLY', co, (1, 1, 0))), R)
    zn = t.math('DIVIDE', z, R)
    flesh = t.mix(t.step(t.noise(co, 140.0, 2.0), 0.62), (0.99, 0.95, 0.74), (0.97, 0.89, 0.62))
    core_d = t.math('ADD', t.math('MULTIPLY', rr, 1.0), t.math('MULTIPLY', t.math('ABSOLUTE', zn), 0.45))
    core = t.math('LESS_THAN', core_d, 0.33)
    c = t.mix(core, flesh, (0.95, 0.86, 0.55))
    ring = t.math('LESS_THAN', t.math('ABSOLUTE', t.math('SUBTRACT', core_d, 0.33)), 0.018)
    c = t.mix(ring, c, (0.78, 0.66, 0.36))
    seed = t.math('LESS_THAN', t.math('ADD', t.math('POWER', t.math('DIVIDE', t.math('SUBTRACT', rr, 0.15), 0.055), 2.0),
                                             t.math('POWER', t.math('DIVIDE', t.math('SUBTRACT', zn, 0.02), 0.17), 2.0)), 1.0)
    c = t.mix(seed, c, (0.32, 0.17, 0.08))
    t.toon(c, spec=0.5, spec_edge=0.7, rough=0.2, shade=(0.85, 0.72, 0.75))
    return t.mat


CUT = cut_mat()
PEELED = apple_mat(1.0, "ApplePeeled")

apple = apple_mesh("Apple")
zmin = min(v.co.z for v in apple.data.vertices)
AZ = BT - zmin
apple.data.materials.append(apple_mat([(1, 0.0), (P0, 0.0), (P1, 1.0)]))
T.outline(apple, 0.0013)

# stem + leaf
stem_m = T.toon_mat("Stem", (0.42, 0.28, 0.14))
leaf_m = T.toon_mat("AppleLeaf", (0.36, 0.66, 0.26), spec=0.5, shade=(0.6, 0.7, 0.7))
stem = T.link(bpy.data.objects.new("StemSet", None))
stem.parent = apple
ztop = max(v.co.z for v in apple.data.vertices if math.hypot(v.co.x, v.co.y) < 0.004)
stem.location = (0, 0, ztop - 0.004)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0022, depth=0.022)
sc = T.active(); sc.location = (0.001, 0, 0.011); sc.rotation_euler = (0, math.radians(12), 0)
T.assign(sc, stem_m, 0.0007); sc.parent = stem
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1.0)
lf = T.active(); lf.scale = (0.016, 0.007, 0.0012); lf.location = (0.014, 0.0, 0.016); lf.rotation_euler = (0.3, -0.35, 0.2)
bpy.ops.object.shade_smooth()
T.assign(lf, leaf_m, 0.0007); lf.parent = stem

# drop in
T.key(apple, 'location', 1, (0, 0, AZ + 0.25))
T.key(apple, 'location', 12, (0, 0, AZ))
T.key(apple, 'scale', 12, (1.08, 1.08, 0.86))
T.key(apple, 'scale', 17, (0.97, 0.97, 1.04))
T.key(apple, 'scale', 22, (1.0, 1.0, 1.0))

bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
T.key(apple, 'rotation_euler', P0, (0, 0, 0))
T.key(apple, 'rotation_euler', P1, (0, 0, 2 * math.pi * N_TURNS))

# paring knife follows the peel line down the right side
pk = T.knife("Paring", length=0.07, height=0.016)
verts = apple.data.vertices


def surface_at(phin):
    phi = (0.10 + 0.83 * phin) * math.pi
    best = None
    for v in verts:
        if v.co.x > 0 and abs(v.co.y) < 0.004:
            ph = math.acos(max(-1, min(1, v.co.z / v.co.length)))
            d = abs(ph - phi)
            if best is None or d < best[0]:
                best = (d, v.co.copy())
    return best[1]


steps = 21
contacts = []
for i in range(steps + 1):
    pn = i / steps
    f = P0 + (P1 - P0) * pn
    c = surface_at(pn)
    wp = Vector((c.x + 0.003, 0.0, c.z + AZ))
    contacts.append((f, wp))
    T.key(pk, 'location', f, tuple(wp + Vector((0.004, -0.012, 0.004))))
    tilt = math.atan2(c.z, c.x)
    T.key(pk, 'rotation_euler', f, (math.radians(10), -tilt * 0.6, math.radians(-80)))
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'BEZIER'
T.key(pk, 'location', P0 - 14, (0.45, 0.1, 0.35))
T.key(pk, 'location', P1 + 14, (0.45, 0.1, 0.35))

# peel ribbon (curve) growing from the knife to a coil on the board
cu = bpy.data.curves.new("Peel", 'CURVE')
cu.dimensions = '3D'
cu.extrude = 0.0055
cu.bevel_depth = 0.0009
cu.bevel_resolution = 1
cu.twist_mode = 'Z_UP'
cu.use_fill_caps = True
sp = cu.splines.new('BEZIER')
coil_c = Vector((0.13, -0.06, BT + 0.003))
fixed = [Vector((0.075, -0.035, BT + 0.035)), Vector((0.095, -0.06, BT + 0.012))]
for i in range(10):
    a = -math.pi / 2 + i * 0.8
    rr = 0.026 - i * 0.0012
    fixed.append(coil_c + Vector((rr * math.cos(a), rr * math.sin(a), 0.0015 * (i % 2))))
sp.bezier_points.add(1 + len(fixed))
for bp in sp.bezier_points:
    bp.handle_left_type = bp.handle_right_type = 'AUTO'
for bp, p in zip(sp.bezier_points[2:], fixed):
    bp.co = p
peel_obj = T.link(bpy.data.objects.new("PeelRibbon", cu))
for f, wp in contacts:
    sp.bezier_points[0].co = wp + Vector((0.004, -0.003, 0.0))
    sp.bezier_points[0].keyframe_insert('co', frame=f)
    sp.bezier_points[1].co = wp + Vector((0.02, -0.02, -0.012))
    sp.bezier_points[1].keyframe_insert('co', frame=f)
cu.bevel_factor_end = 0.0
cu.keyframe_insert('bevel_factor_end', frame=P0)
cu.bevel_factor_end = 1.0
cu.keyframe_insert('bevel_factor_end', frame=P1)
pm = T.NT("PeelMat")
pm.toon((0.85, 0.13, 0.14), spec=0.8, spec_edge=0.55, shade=(0.85, 0.62, 0.7))
cu.materials.append(pm.mat)
T.outline(peel_obj, 0.0008)
T.visible_between([peel_obj], P0 + 2)

# ------------------------------------------------------------------ chopping
def pieces(planes, name):
    """split the base apple mesh by planes through the z axis; returns objects."""
    out = []
    for i, (pn_list) in enumerate(planes):
        o = apple_mesh(f"{name}{i}")
        bm = bmesh.new(); bm.from_mesh(o.data)
        for pn in pn_list:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=pn, clear_outer=True)
            cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                fl = bmesh.ops.edgeloop_fill(bm, edges=cut)
                for f in fl['faces']:
                    f.material_index = 1
        bm.to_mesh(o.data); bm.free()
        for p in o.data.polygons:
            p.use_smooth = p.material_index == 0
        o.data.materials.append(PEELED)
        o.data.materials.append(CUT)
        T.outline(o, 0.0012, even=False)
        out.append(o)
    return out


CH1, CH2, SPLIT = 272, 300, 324
# knife choreography
kn = T.knife()
T.key(kn, 'location', 1, (0.5, 0.15, 0.4))
T.key(kn, 'location', CH1 - 14, (0.5, 0.15, 0.4))
for ch, rotz in ((CH1, 90), (CH2, 0)):
    T.key(kn, 'rotation_euler', ch - 10, (0, 0, math.radians(rotz)))
    T.key(kn, 'location', ch - 8, (0.0, 0.0, AZ + 0.09))
    T.key(kn, 'location', ch - 2, (0.0, 0.0, AZ + 0.05))
    T.key(kn, 'location', ch + 4, (0.0, 0.0, BT + 0.001))
    T.key(kn, 'location', ch + 12, (0.0, 0.0, AZ + 0.1))
T.key(kn, 'location', SPLIT + 10, (0.5, 0.15, 0.4))

T.visible_between([apple], 1, CH1 + 2)
T.key(stem, 'location', CH1 + 1, tuple(stem.location))
T.key(stem, 'location', CH1 + 9, (0.03, -0.02, ztop + 0.06))
T.key(stem, 'location', CH1 + 18, (0.09, 0.08, BT - AZ + 0.004))
T.key(stem, 'rotation_euler', CH1 + 18, (1.4, 0.2, 0.7))

G = 0.006
halves = pieces([[(-1, 0, 0)], [(1, 0, 0)]], "Half")   # +x half, -x half
for o, sx in zip(halves, (1, -1)):
    T.key(o, 'location', CH1 + 2, (0, 0, AZ))
    T.key(o, 'location', CH1 + 10, (sx * G, 0, AZ))
    T.key(o, 'rotation_euler', CH1 + 10, (0, sx * math.radians(6), 0))
    T.key(o, 'rotation_euler', CH2 - 6, (0, 0, 0))
    T.key(o, 'location', CH2 - 6, (sx * G, 0, AZ))
    T.visible_between([o], CH1 + 2, CH2 + 2)
quarters = []
for sx in (1, -1):
    for sy in (1, -1):
        q = pieces([[(-sx, 0, 0), (0, -sy, 0)]], "Quarter")[0]
        T.key(q, 'location', CH2 + 2, (sx * G, 0, AZ))
        T.key(q, 'location', CH2 + 10, (sx * G, sy * G, AZ))
        T.visible_between([q], CH2 + 2, SPLIT)
        quarters.append(q)
# eight wedges fan out like flower petals
wedges = []
for k in range(8):
    a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4
    # keep the side between angles a0..a1 : plane normals point outward of the kept wedge
    n0 = (math.sin(a0), -math.cos(a0), 0)
    n1 = (-math.sin(a1), math.cos(a1), 0)
    w = pieces([[n0, n1]], "Wedge")[0]
    m = (a0 + a1) / 2
    sx = 1 if math.cos(m) > 0 else -1
    sy = 1 if math.sin(m) > 0 else -1
    T.key(w, 'location', SPLIT, (sx * G, sy * G, AZ))
    T.key(w, 'rotation_euler', SPLIT, (0, 0, 0))
    radial = Vector((math.cos(m), math.sin(m), 0))
    q = Quaternion(radial, math.radians(90))
    rot_verts = [q @ v.co for v in w.data.vertices]
    zlow = min(v.z for v in rot_verts)
    cen = sum(rot_verts, Vector()) / len(rot_verts)
    target = Vector((-0.035 + 0.095 * math.cos(m), 0.012 + 0.07 * math.sin(m), 0)) - Vector((cen.x, cen.y, 0))
    fstart = SPLIT + 4 + k * 4
    T.key(w, 'location', fstart, (sx * G, sy * G, AZ))
    T.key(w, 'rotation_euler', fstart, (0, 0, 0))
    mid = Vector((sx * G, sy * G, AZ)) * 0.5 + Vector((target.x, target.y, BT - zlow)) * 0.5 + Vector((0, 0, 0.05))
    T.key(w, 'location', fstart + 8, tuple(mid))
    w.rotation_mode = 'XYZ'
    e = q.to_euler('XYZ')
    T.key(w, 'location', fstart + 16, (target.x, target.y, BT - zlow + 0.0005))
    T.key(w, 'rotation_euler', fstart + 16, tuple(e))
    T.visible_between([w], SPLIT)
    wedges.append(w)

cam = T.camera("Cam", [(1, (0.06, -0.30, 0.17)), (260, (0.07, -0.27, 0.16)), (F_END, (0.01, -0.28, 0.27))],
               [(1, (0.02, 0.0, 0.03)), (260, (0.03, 0.0, 0.03)), (F_END, (-0.005, 0.0, 0.0))], lens=40)
scn.camera = cam
T.sparkles([(random.uniform(-0.09, 0.12), random.uniform(-0.08, 0.06), BT + random.uniform(0.02, 0.09),
             random.randint(380, 410)) for _ in range(8)], F_END, cam=cam)
T.render_settings()
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
