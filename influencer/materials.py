# Skin / eye / nail materials (executed in build.py globals).
import numpy as np

def coords_aligned(obj, keep_armature):
    """Evaluated coordinates index-aligned with obj's own vertices (mask modifier off)."""
    saved = {}
    for m in obj.modifiers:
        if m.type == "MASK" or (m.type == "ARMATURE" and not keep_armature) or m.type == "SUBSURF":
            saved[m.name] = m.show_viewport; m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg); me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    for k, v in saved.items():
        obj.modifiers[k].show_viewport = v
    co = co.reshape(-1, 3)
    M = np.array(obj.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]

def vgroup_weights(obj, name):
    w = np.zeros(len(obj.data.vertices), dtype=np.float32)
    if name not in obj.vertex_groups: return w
    gi = obj.vertex_groups[name].index
    for v in obj.data.vertices:
        for g in v.groups:
            if g.group == gi: w[v.index] = g.weight
    return w

def smooth_attr(obj, vals, iters=3):
    me = obj.data
    e = np.empty(len(me.edges) * 2, dtype=np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    for _ in range(iters):
        acc = vals.copy(); cnt = np.ones_like(vals)
        np.add.at(acc, e[:, 0], vals[e[:, 1]]); np.add.at(acc, e[:, 1], vals[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1)
        vals = acc / cnt
    return vals

def set_attr(obj, name, vals):
    if name in obj.data.attributes: obj.data.attributes.remove(obj.data.attributes[name])
    a = obj.data.attributes.new(name, "FLOAT", "POINT"); a.data.foreach_set("value", vals.astype(np.float32))

REST = coords_aligned(human, keep_armature=False)   # rest pose, shape keys applied
E = np.array(EYE)
EL = np.array(((elo.x + ehi.x) / 2 + (ehi.x - elo.x) / 4, (elo.y + ehi.y) / 2, (elo.z + ehi.z) / 2))
ER = EL * np.array((-1, 1, 1))
EYE_R = (ehi.x - elo.x) / 4                       # approx eyeball radius

def gauss(c, s, scale=(1, 1, 1)):
    d = (REST - np.array(c)) / np.array(scale)
    return np.exp(-np.sum(d * d, axis=1) / (2 * s * s))

head_w = vgroup_weights(human, "head")
face_front = (REST[:, 1] < E[1] + 0.03).astype(np.float32) * (head_w > 0.3)
cheeks = sum(gauss(E + np.array((sx * 0.040, -0.004, -0.032)), 0.016, (1, 1.6, 1.2)) for sx in (1, -1))
nose = gauss(E + np.array((0, -0.030, -0.040)), 0.010)
chin = gauss(E + np.array((0, -0.010, -0.105)), 0.012) * 0.4
ears = vgroup_weights(human, "ears")
redness = np.clip((cheeks * 0.9 + nose * 0.8 + chin) * face_front + ears * 0.5, 0, 1)
set_attr(human, "redness", smooth_attr(human, redness, 2))
lips = smooth_attr(human, vgroup_weights(human, "lips"), 2)
set_attr(human, "lips", lips)
# lash line: thin band hugging the eye opening
lash = np.zeros(len(REST), dtype=np.float32)
for C in (EL, ER):
    d = np.linalg.norm((REST - C) * np.array((1.0, 0.0, 1.6)), axis=1)
    band = np.exp(-((d - EYE_R * 1.08) ** 2) / (2 * (EYE_R * 0.12) ** 2))
    lash = np.maximum(lash, band * (REST[:, 1] < C[1] - EYE_R * 0.3))
set_attr(human, "lashline", smooth_attr(human, lash, 1))
tz = (gauss(E + np.array((0, -0.025, -0.025)), 0.018) + gauss(E + np.array((0, -0.02, 0.045)), 0.03, (1.4, 1, 1))) * face_front
set_attr(human, "tzone", np.clip(tz, 0, 1))
freck = np.clip(gauss(E + np.array((0, -0.03, -0.022)), 0.03, (1.5, 1, 0.8)) * face_front, 0, 1)
set_attr(human, "freckles", freck)
HCm = E + np.array((0.0, 0.085, 0.025))
scalp = ((REST[:, 2] > E[2] + 0.06) | ((REST[:, 1] > E[1] + 0.07) & (REST[:, 2] > E[2] - 0.06))) & (np.linalg.norm(REST - HCm, axis=1) < 0.16)
set_attr(human, "scalp", smooth_attr(human, scalp.astype(np.float32), 3))
nails = np.clip(vgroup_weights(human, "fingernails") + vgroup_weights(human, "toenails"), 0, 1)
set_attr(human, "nails", nails)

# ------------------------------------------------------------------ node helpers
def N(nt, typ, loc=(0, 0), **kw):
    n = nt.nodes.new(typ); n.location = loc
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def L(nt, a, b): nt.links.new(a, b)

def attr(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = name; return a.outputs["Fac"]

def mix(nt, fac, a, b, blend="MIX"):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = blend
    for s, v in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, (int, float)): s.default_value = v
        elif isinstance(v, tuple): s.default_value = v
        else: L(nt, v, s)
    return m.outputs[2]

def math_(nt, op, a, b=0.0, clamp=False):
    m = nt.nodes.new("ShaderNodeMath"); m.operation = op; m.use_clamp = clamp
    for s, v in ((m.inputs[0], a), (m.inputs[1], b)):
        if isinstance(v, (int, float)): s.default_value = v
        else: L(nt, v, s)
    return m.outputs[0]

def skin_material():
    m = bpy.data.materials.new("Elin_Skin"); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    uv = N(nt, "ShaderNodeTexCoord").outputs["UV"]
    # base tone + low-frequency mottling
    mott = N(nt, "ShaderNodeTexNoise", **{"Scale": 60.0, "Detail": 6.0, "Roughness": 0.6})
    L(nt, uv, mott.inputs["Vector"])
    base = mix(nt, 0.5, (0.52, 0.33, 0.22, 1), (0.60, 0.40, 0.28, 1))
    col = mix(nt, mott.outputs["Fac"], (0.49, 0.29, 0.18, 1), (0.62, 0.41, 0.28, 1))
    col = mix(nt, 0.55, base, col)
    # fine blotches (warm/cool)
    bl = N(nt, "ShaderNodeTexNoise", **{"Scale": 400.0, "Detail": 3.0})
    L(nt, uv, bl.inputs["Vector"])
    blf = math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", bl.outputs["Fac"], 0.5), 0.25)
    col = mix(nt, blf, col, (0.62, 0.26, 0.20, 1), "LINEAR_LIGHT")
    # freckles
    vor = N(nt, "ShaderNodeTexVoronoi", **{"Scale": 1500.0, "Randomness": 1.0})
    L(nt, uv, vor.inputs["Vector"])
    fr = N(nt, "ShaderNodeMapRange", **{"From Min": 0.08, "From Max": 0.22, "To Min": 1.0, "To Max": 0.0})
    L(nt, vor.outputs["Distance"], fr.inputs["Value"])
    frn = N(nt, "ShaderNodeTexNoise", **{"Scale": 120.0})
    L(nt, uv, frn.inputs["Vector"])
    frm = math_(nt, "MULTIPLY", fr.outputs["Result"], math_(nt, "MULTIPLY", attr(nt, "freckles"), math_(nt, "GREATER_THAN", frn.outputs["Fac"], 0.5)))
    frm = math_(nt, "MULTIPLY", frm, 0.45)
    col = mix(nt, frm, col, (0.36, 0.17, 0.09, 1))
    # flush, lips, lash line, nails
    col = mix(nt, math_(nt, "MULTIPLY", attr(nt, "redness"), 0.22), col, (0.62, 0.20, 0.16, 1))
    col = mix(nt, math_(nt, "MULTIPLY", attr(nt, "lips"), 0.75), col, (0.42, 0.13, 0.13, 1))
    col = mix(nt, math_(nt, "MULTIPLY", attr(nt, "lashline"), 0.55), col, (0.12, 0.06, 0.04, 1))
    col = mix(nt, math_(nt, "MULTIPLY", attr(nt, "nails"), 0.7), col, (0.78, 0.55, 0.50, 1))
    col = mix(nt, math_(nt, "MULTIPLY", attr(nt, "scalp"), 0.85), col, (0.20, 0.15, 0.09, 1))
    L(nt, col, bs.inputs["Base Color"])
    # roughness: oilier T-zone and lips, matte elsewhere
    rn = N(nt, "ShaderNodeTexNoise", **{"Scale": 250.0, "Detail": 4.0})
    L(nt, uv, rn.inputs["Vector"])
    r = math_(nt, "ADD", 0.46, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", rn.outputs["Fac"], 0.5), 0.16))
    r = math_(nt, "SUBTRACT", r, math_(nt, "MULTIPLY", attr(nt, "tzone"), 0.08))
    r = math_(nt, "SUBTRACT", r, math_(nt, "MULTIPLY", attr(nt, "lips"), 0.12))
    r = math_(nt, "SUBTRACT", r, math_(nt, "MULTIPLY", attr(nt, "nails"), 0.25))
    L(nt, r, bs.inputs["Roughness"])
    # pores + micro texture
    pv = N(nt, "ShaderNodeTexVoronoi", **{"Scale": 2600.0}); L(nt, uv, pv.inputs["Vector"])
    pr = N(nt, "ShaderNodeMapRange", **{"From Min": 0.0, "From Max": 0.35, "To Min": 0.0, "To Max": 1.0})
    L(nt, pv.outputs["Distance"], pr.inputs["Value"])
    mn = N(nt, "ShaderNodeTexNoise", **{"Scale": 5000.0, "Detail": 2.0}); L(nt, uv, mn.inputs["Vector"])
    h = math_(nt, "ADD", pr.outputs["Result"], math_(nt, "MULTIPLY", mn.outputs["Fac"], 0.6))
    ln = N(nt, "ShaderNodeTexWave", **{"Scale": 900.0, "Distortion": 3.0}); ln.bands_direction = "X"
    L(nt, uv, ln.inputs["Vector"])
    h = math_(nt, "ADD", h, math_(nt, "MULTIPLY", ln.outputs["Fac"], math_(nt, "MULTIPLY", attr(nt, "lips"), 1.5)))
    bump = N(nt, "ShaderNodeBump", **{"Strength": 0.22, "Distance": 0.0004})
    L(nt, h, bump.inputs["Height"]); L(nt, bump.outputs["Normal"], bs.inputs["Normal"])
    # subsurface + sheen (peach fuzz)
    bs.subsurface_method = "RANDOM_WALK_SKIN"
    bs.inputs["Subsurface Weight"].default_value = 1.0
    bs.inputs["Subsurface Radius"].default_value = (1.0, 0.36, 0.18)
    bs.inputs["Subsurface Scale"].default_value = 0.0025
    bs.inputs["Specular IOR Level"].default_value = 0.5
    bs.inputs["IOR"].default_value = 1.4
    bs.inputs["Sheen Weight"].default_value = 0.08
    bs.inputs["Sheen Roughness"].default_value = 0.4
    return m

skin = skin_material()
human.data.materials.clear(); human.data.materials.append(skin)
for p in human.data.polygons: p.material_index = 0; p.use_smooth = True
sub = human.modifiers.new("Subdiv", "SUBSURF"); sub.levels = 1; sub.render_levels = 2

# eyes: tweak MPFB procedural eye group
emat = eyes.material_slots[0].material
for n in emat.node_tree.nodes:
    if n.type == "GROUP":
        vals = {"IrisMajorColor": (0.20, 0.36, 0.42, 1), "IrisMinorColor": (0.09, 0.15, 0.17, 1),
                "IrisSection4Color": (0.03, 0.05, 0.06, 1), "EyeWhiteColor": (0.80, 0.74, 0.70, 1),
                "PupilSize": 0.34, "IrisToEyeWhiteRelation": 0.40}
        for k, v in vals.items():
            if k in n.inputs: n.inputs[k].default_value = v
for p in eyes.data.polygons: p.use_smooth = True
