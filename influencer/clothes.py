# Garments cut from the body mesh by bone-weight regions (executed in build.py globals).
# Cropped ribbed tank + high-waisted jeans. Each garment keeps the body's vertex groups,
# so it deforms with the same rig. Body skin hidden under the cloth is masked out.
import bmesh
import numpy as np

BONES = [g.name for g in human.vertex_groups]
def bone_z(name, end="head"):
    b = rig.data.bones[name]; return (rig.matrix_world @ (b.head_local if end == "head" else b.tail_local)).z

nv = len(human.data.vertices)
deform = [b.name for b in rig.data.bones]
Wm = np.zeros((nv, len(deform)), np.float32)
gidx = {human.vertex_groups[n].index: i for i, n in enumerate(deform) if n in human.vertex_groups}
for v in human.data.vertices:
    for g in v.groups:
        if g.group in gidx: Wm[v.index, gidx[g.group]] = g.weight
dom = np.array(deform)[Wm.argmax(1)]
dom[Wm.max(1) <= 0] = ""
X, Y, Z = REST[:, 0], REST[:, 1], REST[:, 2]
REAL = vgroup_weights(human, "body") > 0.5          # excludes MakeHuman helper geometry
ax = np.abs(X)

TORSO = {"spine01", "spine02", "spine03", "spine04", "breast.L", "breast.R"}
CLAV = {"clavicle.L", "clavicle.R", "shoulder01.L", "shoulder01.R"}
z_clav = bone_z("clavicle.L")
hem_z = bone_z("spine03") + 0.035
arm_z = bone_z("shoulder01.L", "tail") - 0.075
back_y = np.median(Y[np.isin(dom, list(TORSO))])
front = Y < back_y
neck_z = np.where(front, z_clav - 0.020 - 0.075 * np.exp(-(X / 0.075) ** 2), z_clav + 0.02 - 0.03 * np.exp(-(X / 0.08) ** 2))
NOT_TOP = [n for n in deform if n.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "neck", "head", "jaw"))]
cols = [deform.index(n) for n in NOT_TOP]
limb_w = Wm[:, cols].sum(1)
body_ok = (limb_w < 0.25)
in_torso = body_ok & (Z > hem_z) & (Z < neck_z) & ~((ax > 0.112) & (Z > arm_z))
strap = body_ok & (ax > 0.050) & (ax < 0.094) & (Z >= arm_z - 0.02) & (Z < z_clav + 0.10)
top_sel = (in_torso | strap) & REAL

LEGS = {"pelvis.L", "pelvis.R", "upperleg01.L", "upperleg01.R", "upperleg02.L", "upperleg02.R",
        "lowerleg01.L", "lowerleg01.R", "lowerleg02.L", "lowerleg02.R", "spine05", "root", "spine04"}
waist_z = bone_z("spine04") + 0.045
ankle_z = bone_z("foot.L") + 0.045
jeans_sel = np.isin(dom, list(LEGS)) & (Z < waist_z) & (Z > ankle_z)
jeans_sel &= REAL

def make_garment(name, vsel, offset_fn, mat, thick=0.0015, smooth=2):
    me = human.data.copy(); me.name = name
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    ob.parent = human.parent; ob.matrix_world = human.matrix_world.copy()
    # bake the shape-key mix into plain vertex coordinates
    ob.shape_key_clear()
    inv = np.array(ob.matrix_world.inverted())
    loc = REST @ inv[:3, :3].T + inv[:3, 3]
    me.vertices.foreach_set("co", loc.astype(np.float32).reshape(-1))
    oi = me.attributes.new("orig_idx", "INT", "POINT"); oi.data.foreach_set("value", np.arange(len(me.vertices), dtype=np.int32))
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    kill = [f for f in bm.faces if not all(vsel[v.index] for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # drop tiny islands
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    seen = set(); islands = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; isl = []
        while stack:
            g = stack.pop()
            if g.index in seen: continue
            seen.add(g.index); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: stack.append(h)
        islands.append(isl)
    for isl in islands:
        if len(isl) < 40:
            bmesh.ops.delete(bm, geom=isl, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset_fn(np.array(v.co))
    # smooth the cut edges along the boundary loop so hems/straps are clean curves
    bverts = [v for v in bm.verts if v.is_boundary]
    for _ in range(12):
        newco = {}
        for v in bverts:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                newco[v] = v.co * 0.4 + (nb[0].co + nb[1].co) * 0.3
        for v, c in newco.items(): v.co = c
    for _ in range(smooth):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(me); bm.free()
    kept = np.empty(len(me.vertices), np.int32); me.attributes["orig_idx"].data.foreach_get("value", kept)
    ob["kept"] = kept.tolist()
    for m in list(ob.modifiers):
        if m.type != "ARMATURE": ob.modifiers.remove(m)
    so = ob.modifiers.new("Solidify", "SOLIDIFY"); so.thickness = thick; so.offset = 1.0; so.use_even_offset = True
    su = ob.modifiers.new("Subdiv", "SUBSURF"); su.levels = 1; su.render_levels = 2
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return ob

def tex_mat(name, color, rough, kind):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    bs.inputs["Roughness"].default_value = rough
    if kind == "rib":
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.bands_direction = "X"; wv.wave_profile = "SIN"
        wv.inputs["Scale"].default_value = 260.0; wv.inputs["Distortion"].default_value = 0.4
        nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.0008
        nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        nt.links.new(wv.outputs["Fac"], mx.inputs[0])
        mx.inputs[6].default_value = tuple(c * 0.85 for c in color[:3]) + (1,); mx.inputs[7].default_value = color
        nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
        bs.inputs["Sheen Weight"].default_value = 0.4
    else:  # denim: diagonal twill + fading
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(35))
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 900.0; wv.inputs["Distortion"].default_value = 1.5
        nt.links.new(mp.outputs[0], wv.inputs["Vector"])
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 1500.0
        nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])
        a = nt.nodes.new("ShaderNodeMix"); a.data_type = "RGBA"
        nt.links.new(nz.outputs["Fac"], a.inputs[0])
        a.inputs[6].default_value = color; a.inputs[7].default_value = (0.30, 0.42, 0.58, 1)
        b = nt.nodes.new("ShaderNodeMix"); b.data_type = "RGBA"; b.blend_type = "MULTIPLY"
        b.inputs[0].default_value = 0.5
        nt.links.new(a.outputs[2], b.inputs[6])
        r = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(wv.outputs["Fac"], r.inputs[0])
        r.color_ramp.elements[0].color = (0.75, 0.78, 0.85, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(r.outputs[0], b.inputs[7])
        nt.links.new(b.outputs[2], bs.inputs["Base Color"])
        h = nt.nodes.new("ShaderNodeMath"); h.operation = "ADD"
        nt.links.new(wv.outputs["Fac"], h.inputs[0]); nt.links.new(fine.outputs["Fac"], h.inputs[1])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.0005
        nt.links.new(h.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return m

top_mat = tex_mat("Elin_Top", (0.80, 0.76, 0.68, 1), 0.75, "rib")
jeans_mat = tex_mat("Elin_Jeans", (0.10, 0.17, 0.30, 1), 0.8, "denim")

def top_offset(p):
    return 0.0018                     # fitted knit
def jeans_offset(p):
    knee = bone_z("lowerleg01.L")
    if p[2] < knee:  # straight-leg: looser towards the ankle
        return 0.004 + 0.012 * (knee - p[2]) / (knee - ankle_z)
    return 0.0035

top = make_garment("Elin_Top", top_sel, top_offset, top_mat, thick=0.0018)
jeans = make_garment("Elin_Jeans", jeans_sel, jeans_offset, jeans_mat, thick=0.0025)

# hide the skin that is fully covered (eroded selection so edges never show a gap)
def erode(sel, rings):
    me = human.data
    e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    s = sel.copy()
    for _ in range(rings):
        bad = ~s
        nb = np.zeros_like(s)
        np.logical_or.at(nb, e[:, 0], bad[e[:, 1]]); np.logical_or.at(nb, e[:, 1], bad[e[:, 0]])
        s = s & ~nb
    return s
def kept_mask(ob):
    k = np.zeros(nv, bool); k[np.array(ob["kept"], dtype=np.int64)] = True; return k
hide = erode(kept_mask(top), 2) | erode(kept_mask(jeans), 2)
hg = human.vertex_groups.new(name="Delete.clothes")
hg.add([int(i) for i in np.where(hide)[0]], 1.0, "REPLACE")
mk = human.modifiers.new("Hide under clothes", "MASK"); mk.vertex_group = "Delete.clothes"; mk.invert_vertex_group = True
# keep order: armature, masks, subdiv
human.modifiers.move(human.modifiers.find("Subdiv"), len(human.modifiers) - 1)
print("CLOTHES OK", int(top_sel.sum()), int(jeans_sel.sum()))
