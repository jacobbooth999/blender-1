# Procedural groom: scalp hair, brows, lashes (executed in build.py globals, after pose.py).
# Guides are grown step by step: combed along the scalp away from the part, pulled down by
# gravity, kept outside the (posed) body with a BVH; then children are interpolated from
# nearby guides with tip clumping, waves, frizz and a few flyaways.
import numpy as np
from mathutils.bvhtree import BVHTree
rng = np.random.default_rng(7)

HAIR_COUNT = int(os.environ.get("HAIR_COUNT", "60000"))
GUIDES = 900
NPTS = 40

dg = bpy.context.evaluated_depsgraph_get()
ev = human.evaluated_get(dg)
bm_mesh = ev.to_mesh()
MW = np.array(human.matrix_world)
V = np.empty(len(bm_mesh.vertices) * 3, np.float32); bm_mesh.vertices.foreach_get("co", V)
V = V.reshape(-1, 3) @ MW[:3, :3].T + MW[:3, 3]
bm_mesh.calc_loop_triangles()
T = np.empty(len(bm_mesh.loop_triangles) * 3, np.int32); bm_mesh.loop_triangles.foreach_get("vertices", T)
T = T.reshape(-1, 3)
ev.to_mesh_clear()
BVH = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(t) for t in T])

Ev = np.array(EYE)
# head centre: roughly 2.5 cm above eye line, 9 cm behind it
HC = Ev + np.array((0.0, 0.085, 0.025))
PART_X = 0.014                           # part slightly to her left

def hair_region(p):
    """True where scalp hair grows (head-relative hairline)."""
    d = p - HC
    if d[2] < -0.13: return False
    az = math.degrees(math.atan2(abs(d[0]), -d[1]))   # 0 = front, 180 = back
    zrel = p[2] - Ev[2]
    knots = [(0, 0.070), (25, 0.068), (50, 0.050), (70, 0.032), (82, 0.018), (92, 0.040),
             (110, 0.040), (125, -0.040), (150, -0.080), (180, -0.095)]
    for (a0, z0), (a1, z1) in zip(knots, knots[1:]):
        if a0 <= az <= a1:
            thr = z0 + (z1 - z0) * (az - a0) / (a1 - a0); break
    return zrel > thr

# --- sample roots on head triangles inside the hairline
tri_c = V[T].mean(axis=1)
near = np.linalg.norm(tri_c - HC, axis=1) < 0.16
cand = np.where(near)[0]
keep = np.array([hair_region(tri_c[i]) for i in cand])
htris = cand[keep]
a = V[T[htris, 1]] - V[T[htris, 0]]; b = V[T[htris, 2]] - V[T[htris, 0]]
tri_area = 0.5 * np.linalg.norm(np.cross(a, b), axis=1)
prob = tri_area / tri_area.sum()

def sample_roots(n):
    ti = rng.choice(len(htris), n, p=prob)
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    w0, w1, w2 = 1 - s, s * (1 - r2), s * r2
    tri = T[htris[ti]]
    return V[tri[:, 0]] * w0[:, None] + V[tri[:, 1]] * w1[:, None] + V[tri[:, 2]] * w2[:, None]

def surf(p):
    loc, nrm, idx, dist = BVH.find_nearest(Vector(p))
    return np.array(loc), np.array(nrm)

CROWN = HC + np.array((0.004, 0.045, 0.085))
FACE_HALF = 0.074
CHIN_Z = Ev[2] - 0.125
SHOULDER_Z = Ev[2] - 0.20

def grow(root, length, front, lift, seed):
    r = np.random.default_rng(seed)
    q, n = surf(root)
    d = root - HC
    # comb direction
    if d[1] < CROWN[1] - HC[1] and root[2] > Ev[2] + 0.02:
        side = 1.0 if root[0] >= PART_X else -1.0
        comb = np.array((side, 0.25 + 0.3 * r.random(), -0.35))
    else:
        comb = root - CROWN; comb[2] = min(comb[2], 0) - 0.05
    comb = comb - n * np.dot(comb, n); comb /= np.linalg.norm(comb) + 1e-9
    step = length / (NPTS - 1)
    pts = [root.copy()]
    p = root + n * 0.0005
    v = comb.copy()
    off = 0.0015 + lift
    for i in range(1, NPTS):
        s = i * step
        g = min(1.0, s / 0.06)
        force = np.array((0, 0, -1.0)) * (0.35 + 0.9 * g)
        if p[2] < Ev[2] - 0.05:                      # below the ears: decide front / back
            force += np.array((0, -0.55 if front else 0.45, 0))
            if front and p[2] < SHOULDER_Z + 0.02:   # drape over the shoulder onto the chest
                force += np.array((math.copysign(0.25, p[0]), -0.35, 0))
        v = v * 0.72 + force * 0.28
        v /= np.linalg.norm(v)
        p = p + v * step
        # keep the face clear
        if p[1] < HC[1] - 0.05 and CHIN_Z - 0.03 < p[2] < Ev[2] + 0.06 and abs(p[0]) < FACE_HALF:
            p[0] = math.copysign(FACE_HALF, p[0] if abs(p[0]) > 1e-4 else root[0])
        # collide with body
        q, n2 = surf(p)
        dv = p - q
        if np.dot(dv, n2) < off or np.linalg.norm(dv) < off:
            p = q + n2 * off
            v = v - n2 * min(0, np.dot(v, n2)); v /= np.linalg.norm(v) + 1e-9
        pts.append(p.copy())
    return np.array(pts)

# --- guides
groots = sample_roots(GUIDES)
gfront = np.zeros(GUIDES, bool)
glen = np.zeros(GUIDES)
gpaths = np.zeros((GUIDES, NPTS, 3))
for i, rt in enumerate(groots):
    d = rt - HC
    az = math.degrees(math.atan2(d[0], -d[1]))        # signed: + = her left
    front = (abs(az) < 75 and (az > 0 or rng.random() < 0.35))
    gfront[i] = front
    L_ = 0.50 + 0.06 * rng.random()
    if d[1] < -0.05: L_ *= 0.88 + 0.08 * rng.random()  # face-framing pieces a little shorter
    glen[i] = L_
    lift = 0.002 + 0.010 * rng.random() ** 1.5        # volume layers
    gpaths[i] = grow(rt, L_, front, lift, i)
print("GUIDES DONE")

# --- waves on guides (S-waves that start below the crown)
def add_waves(paths, amp, wl, phase):
    out = paths.copy()
    n = paths.shape[0]
    t = np.linspace(0, 1, NPTS)
    for i in range(n):
        P = paths[i]
        tang = np.gradient(P, axis=0); tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
        outw = P - HC; outw[:, 2] *= 0.3; outw /= np.linalg.norm(outw, axis=1, keepdims=True) + 1e-9
        b = np.cross(tang, outw); b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9
        s = t * glen_all[i]
        ramp = np.clip((s - 0.10) / 0.12, 0, 1)
        A = amp[i] * ramp
        ph = 2 * math.pi * s / wl[i] + phase[i]
        out[i] = P + b * (A * np.sin(ph))[:, None] + outw * (0.5 * A * np.cos(ph))[:, None]
    return out

glen_all = glen
gpaths_w = add_waves(gpaths, 0.016 + 0.008 * rng.random(GUIDES), 0.085 + 0.02 * rng.random(GUIDES), rng.random(GUIDES) * 6.28)

# --- children
croots = sample_roots(HAIR_COUNT)
gr = groots
k = 4
# interpolate only between guides of the same group (side of the part x front/back drape),
# so children never blend a left-combed and a right-combed guide across the face
gside = (gr[:, 0] >= PART_X).astype(int) * 2 + gfront.astype(int)
dall = ((croots[:, None, :] - gr[None, :, :]) ** 2).sum(-1)
cgroup = gside[np.argmin(dall, 1)]
idx = np.zeros((HAIR_COUNT, k), int); dk = np.zeros((HAIR_COUNT, k))
for gval in np.unique(cgroup):
    cm = np.where(cgroup == gval)[0]; gm = np.where(gside == gval)[0]
    dd = dall[np.ix_(cm, gm)]
    kk = min(k, len(gm))
    part = np.argpartition(dd, kk - 1, axis=1)[:, :kk]
    if kk < k: part = np.concatenate([part, np.repeat(part[:, :1], k - kk, 1)], 1)
    idx[cm] = gm[part]; dk[cm] = np.take_along_axis(dd, part, 1)
del dall
w = 1.0 / (np.sqrt(dk) + 0.002); w /= w.sum(1, keepdims=True)
rel = gpaths_w[idx] - gpaths_w[idx][:, :, :1, :]            # (N,k,NPTS,3)
cpaths = croots[:, None, :] + np.einsum("nk,nkpd->npd", w, rel)
prim = idx[np.arange(HAIR_COUNT), np.argmin(dk, 1)]
t = np.linspace(0, 1, NPTS)[None, :, None]
clump = (0.35 + 0.35 * rng.random(HAIR_COUNT))[:, None, None] * t ** 1.3
cpaths = cpaths + clump * (gpaths_w[prim] + (croots - gr[prim])[:, None, :] * (1 - t) * 0.5 - cpaths)
# frizz: smooth random offsets growing to the tips (6 control values per strand, tent-interpolated)
fr = rng.normal(0, 1, (HAIR_COUNT, 6, 3))
fri = np.empty((HAIR_COUNT, NPTS, 3))
tt = np.linspace(0, 1, NPTS)
for c in range(3):
    fri[:, :, c] = (fr[:, :, c][:, :, None] * np.maximum(0, 1 - np.abs(tt[None, None, :] * 5 - np.arange(6)[None, :, None]))).sum(1)
stray = rng.random(HAIR_COUNT) < 0.03
famp = np.where(stray, 0.006, 0.0015)[:, None, None] * tt[None, :, None] ** 1.5
cpaths = cpaths + fri * famp
# length variation (trim by resampling)
lf = 0.82 + 0.18 * rng.random(HAIR_COUNT)
lf[stray] *= 0.6
src = np.linspace(0, 1, NPTS)
u = src[None, :] * lf[:, None] * (NPTS - 1)
i0 = np.clip(np.floor(u).astype(int), 0, NPTS - 2); fu = (u - i0)[:, :, None]
ar = np.arange(HAIR_COUNT)[:, None]
cpaths = cpaths[ar, i0] * (1 - fu) + cpaths[ar, i0 + 1] * fu

# keep face and throat clear for every strand
fx = cpaths[..., 0]; fy = cpaths[..., 1]; fz = cpaths[..., 2]
sgn = np.sign(croots[:, 0:1] - PART_X + 1e-6) * np.ones_like(fx)
face_box = (fy < HC[1] - 0.05) & (fz > CHIN_Z - 0.03) & (fz < Ev[2] + 0.06) & (np.abs(fx) < FACE_HALF)
neck_box = (fy < HC[1] - 0.03) & (fz > SHOULDER_Z - 0.02) & (fz <= CHIN_Z - 0.03) & (np.abs(fx) < 0.062)
deep = (face_box & (np.abs(fx) < FACE_HALF - 0.012)) | (neck_box & (np.abs(fx) < 0.05)) | ((face_box | neck_box) & (np.sign(fx) != sgn))
cull = deep.any(1)
cpaths[..., 0] = np.where(face_box, sgn * FACE_HALF, np.where(neck_box, sgn * 0.062, fx))
cpaths = cpaths[~cull]; croots = croots[~cull]
print("CULLED", int(cull.sum()))
HAIR_COUNT = len(cpaths)
# collision fix for the part that sits on the head
for i in range(HAIR_COUNT):
    for j in range(1, 14):
        p = cpaths[i, j]
        loc, nrm, _, dist = BVH.find_nearest(Vector(p))
        if loc is None: continue
        dv = p - np.array(loc)
        if np.dot(dv, np.array(nrm)) < 0.0012:
            cpaths[i, j] = np.array(loc) + np.array(nrm) * 0.0012
print("CHILDREN DONE")

def make_curves(name, paths, r_root, r_tip, mat):
    n, m = paths.shape[0], paths.shape[1]
    cd = bpy.data.hair_curves.new(name)
    cd.add_curves([m] * n)
    cd.position_data.foreach_set("vector", paths.reshape(-1).astype(np.float32))
    rad = cd.attributes.new("radius", "FLOAT", "POINT")
    tt = np.tile(np.linspace(0, 1, m), n)
    rad.data.foreach_set("value", (r_root + (r_tip - r_root) * tt ** 1.5).astype(np.float32))
    ob = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(ob)
    cd.materials.append(mat)
    # follow the head bone
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = "head"
    bpy.context.view_layer.update()
    ob.matrix_world = Matrix.Identity(4)      # keep strands where they were groomed
    return ob

def hair_material(name, mel_root, mel_len, redness, rough=0.32, root_len=0.12):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hb.parametrization = "MELANIN"
    try: hb.model = "HUANG"
    except Exception: pass
    info = nt.nodes.new("ShaderNodeHairInfo")
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0; ramp.inputs["From Max"].default_value = root_len
    ramp.inputs["To Min"].default_value = mel_root; ramp.inputs["To Max"].default_value = mel_len
    nt.links.new(info.outputs["Intercept"], ramp.inputs["Value"])
    # per-strand variation -> natural highlights / lowlights
    jit = nt.nodes.new("ShaderNodeMath"); jit.operation = "MULTIPLY_ADD"
    nt.links.new(info.outputs["Random"], jit.inputs[0]); jit.inputs[1].default_value = 0.22; jit.inputs[2].default_value = -0.11
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"; add.use_clamp = True
    nt.links.new(ramp.outputs["Result"], add.inputs[0]); nt.links.new(jit.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], hb.inputs["Melanin"])
    for k, v in (("Melanin Redness", redness), ("Roughness", rough), ("Radial Roughness", 0.35), ("Coat", 0.15),
                 ("Random Roughness", 0.15), ("Random Color", 0.1), ("Aspect Ratio", 0.85)):
        if k in hb.inputs: hb.inputs[k].default_value = v
    nt.links.new(hb.outputs[0], out.inputs[0])
    return m

hair_mat = hair_material("Elin_Hair", 0.42, 0.12, 0.32)
hair_obj = make_curves("Elin_Hair", cpaths, float(os.environ.get("HAIR_R", "0.00005")), 0.000015, hair_mat)

# ------------------------------------------------------------------ brows
def brow_strands(C, side, n):
    tries = 0
    out = []
    while len(out) < n and tries < n * 40:
        tries += 1
        dx = -0.015 + 0.047 * rng.random()          # inner -> outer (outward = +)
        arch = 0.0105 + 0.0048 * math.exp(-((dx - 0.017) / 0.016) ** 2) - 0.003 * max(0, dx - 0.022) / 0.01
        thick = 0.0055 - 0.0037 * (dx + 0.015) / 0.047
        dz = arch + thick * rng.random()
        p = np.array((C[0] + side * dx, C[1] - 0.05, C[2] + dz))
        hit, nrm, _, _ = BVH.ray_cast(Vector(p), Vector((0, 1, 0)), 0.1)
        if hit is None: continue
        root = np.array(hit); nrm = np.array(nrm)
        u = (dx + 0.015) / 0.047
        if u < 0.18: dirv = np.array((side * 0.6, 0, 0.8))           # inner hairs point up and out
        else: dirv = np.array((side * 1.0, 0, 0.25 - 0.5 * u))       # then outward, tail down
        dirv = dirv - nrm * np.dot(dirv, nrm); dirv /= np.linalg.norm(dirv)
        L_ = 0.006 + 0.004 * rng.random()
        m = 6
        path = [root + nrm * 0.0002 + dirv * L_ * (j / (m - 1)) + nrm * 0.0009 * math.sin(math.pi * j / (m - 1)) for j in range(m)]
        out.append(np.array(path))
    return np.array(out)

brow_paths = np.concatenate([brow_strands(EL, 1, 900), brow_strands(ER, -1, 900)])
brow_mat = hair_material("Elin_Brows", 0.45, 0.45, 0.03, rough=0.4, root_len=1.0)
brow_obj = make_curves("Elin_Brows", brow_paths, 0.00003, 0.000008, brow_mat)

# ------------------------------------------------------------------ lashes
REST_POSED = coords_aligned(human, keep_armature=True)
def lash_strands(group, upper, n):
    w = vgroup_weights(human, group)
    P = REST_POSED[w > 0.5]
    C = EL if P[:, 0].mean() > 0 else ER
    # root ring = helper verts closest to the eyeball
    dist = np.linalg.norm(P - C, axis=1)
    roots = P[dist <= np.percentile(dist, 45)]
    tips = P[dist > np.percentile(dist, 55)]
    order = np.argsort(roots[:, 0]); roots = roots[order]
    out = []
    for _ in range(n):
        j = rng.random() * (len(roots) - 1); j0 = int(j); f = j - j0
        r = roots[j0] * (1 - f) + roots[min(j0 + 1, len(roots) - 1)] * f
        tip = tips[np.argmin(np.linalg.norm(tips - r, axis=1))]
        d = tip - r; d[1] -= 0.002
        if upper: d[2] = abs(d[2]) + 0.002
        else: d[2] = -abs(d[2]) - 0.001
        d /= np.linalg.norm(d)
        edge = min(f + j0, len(roots) - 1 - j0 - f) / max(1, len(roots) - 1)
        L_ = (0.0085 if upper else 0.004) * (0.6 + 0.8 * min(1, edge * 3)) * (0.8 + 0.4 * rng.random())
        if upper: L_ *= 1.0 + 0.3 * (1 if (r[0] - C[0]) * np.sign(C[0]) > 0 else 0)  # longer at outer corner
        curl = np.array((0, -0.3 if upper else -0.15, 1.0 if upper else -1.0)) * L_ * 0.35
        path = [r + d * L_ * s + curl * s * s for s in np.linspace(0, 1, 6)]
        out.append(np.array(path))
    return np.array(out)

try:
    lash_paths = np.concatenate([lash_strands("helper-l-eyelashes-1", True, 110), lash_strands("helper-r-eyelashes-1", True, 110),
                                 lash_strands("helper-l-eyelashes-2", False, 50), lash_strands("helper-r-eyelashes-2", False, 50)])
    lash_mat = hair_material("Elin_Lashes", 0.95, 0.95, 0.2, rough=0.3, root_len=1.0)
    lash_obj = make_curves("Elin_Lashes", lash_paths, 0.00006, 0.00001, lash_mat)
except Exception as e:
    print("LASHES FAILED", e)

bpy.context.scene.cycles_curves.shape = "THICK"
bpy.context.scene.cycles_curves.subdivisions = 2
print("HAIR OK", HAIR_COUNT)
