"""Shared toon / anime-style helpers for the cooking shorts (bpy 5.x, EEVEE)."""
import bpy, bmesh, math, random
from mathutils import Vector, noise

FPS = 24
OUTLINE_COL = (0.07, 0.045, 0.035)
SUN_DIR = Vector((-0.5, 0.45, 1.0)).normalized()
AMBIENT = 0.15
_outline_mat = None


# ------------------------------------------------------------------ scene
def reset(frames, seed=1):
    global _outline_mat
    _outline_mat = None
    random.seed(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.frame_start, s.frame_end = 1, frames
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'BEZIER'
    return s


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mesh_obj(name, verts, faces, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    return link(bpy.data.objects.new(name, me))


def active():
    return bpy.context.active_object


def key(obj, path, frame, value=None):
    if value is not None:
        setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame)


def keys(obj, path, seq):
    for f, v in seq:
        key(obj, path, f, v)


def visible_between(objs, f_on, f_off=None):
    for o in objs:
        o.hide_render = True
        o.hide_viewport = False
        o.keyframe_insert('hide_render', frame=1)
        if f_on > 1:
            o.keyframe_insert('hide_render', frame=f_on - 1)
        o.hide_render = False
        o.keyframe_insert('hide_render', frame=max(1, f_on))
        if f_off is not None:
            o.hide_render = True
            o.keyframe_insert('hide_render', frame=f_off)


# ------------------------------------------------------------------ node helper
class NT:
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')

    def n(self, t, **kw):
        node = self.nt.nodes.new(t)
        for k, v in kw.items():
            if hasattr(node, k) and not k[0].isupper():
                setattr(node, k, v)
            else:
                node.inputs[k].default_value = v
        return node

    def l(self, a, b):
        self.nt.links.new(a, b)

    def _in(self, sock, v):
        if isinstance(v, (int, float)):
            try:
                sock.default_value = v
            except TypeError:
                sock.default_value = [v] * len(sock.default_value)
        elif isinstance(v, tuple):
            sock.default_value = v if len(v) == len(sock.default_value) else (*v, 1)
        else:
            self.l(v, sock)

    def math(self, op, a, b=None, clamp=False):
        m = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        self._in(m.inputs[0], a)
        if b is not None:
            self._in(m.inputs[1], b)
        return m.outputs[0]

    def vmath(self, op, a, b=None):
        m = self.n('ShaderNodeVectorMath', operation=op)
        self._in(m.inputs[0], a)
        if b is not None:
            self._in(m.inputs[1], b)
        return m.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else m.outputs[0]

    def step(self, v, edge):  # 1 where v > edge
        return self.math('GREATER_THAN', v, edge)

    def mrange(self, v, fmin, fmax, tmin=0.0, tmax=1.0, smooth=False):
        m = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        self._in(m.inputs['Value'], v)
        for k, val in (('From Min', fmin), ('From Max', fmax), ('To Min', tmin), ('To Max', tmax)):
            self._in(m.inputs[k], val)
        return m.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        m = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        self._in(m.inputs[0], fac)
        self._in(m.inputs[6], a)
        self._in(m.inputs[7], b)
        return m.outputs[2]

    def value(self, ks):
        v = self.n('ShaderNodeValue')
        for f, val in ks:
            v.outputs[0].default_value = val
            v.outputs[0].keyframe_insert('default_value', frame=f)
        return v.outputs[0]

    def coord(self, kind='Object'):
        return self.n('ShaderNodeTexCoord').outputs[kind]

    def sep(self, vec):
        s = self.n('ShaderNodeSeparateXYZ')
        self.l(vec, s.inputs[0])
        return s.outputs

    def noise(self, vec, scale, detail=2.0, w=None, rough=0.5, dist=0.0):
        kw = {}
        if w is not None:
            kw['noise_dimensions'] = '4D'
        nz = self.n('ShaderNodeTexNoise', **kw)
        nz.inputs['Scale'].default_value = scale
        nz.inputs['Detail'].default_value = detail
        nz.inputs['Roughness'].default_value = rough
        nz.inputs['Distortion'].default_value = dist
        self.l(vec, nz.inputs['Vector'])
        if w is not None:
            self._in(nz.inputs['W'], w)
        return nz.outputs['Fac']

    def voronoi(self, vec, scale, out='Distance'):
        v = self.n('ShaderNodeTexVoronoi')
        v.inputs['Scale'].default_value = scale
        self.l(vec, v.inputs['Vector'])
        return v.outputs[out]

    def attr(self, name):
        return self.n('ShaderNodeAttribute', attribute_name=name).outputs['Fac']

    def emit(self, col, strength=1.0, alpha=None):
        e = self.n('ShaderNodeEmission')
        self._in(e.inputs['Color'], col)
        e.inputs['Strength'].default_value = strength
        if alpha is None:
            self.l(e.outputs[0], self.out.inputs['Surface'])
        else:
            tr = self.n('ShaderNodeBsdfTransparent')
            m = self.n('ShaderNodeMixShader')
            self._in(m.inputs[0], alpha)
            self.l(tr.outputs[0], m.inputs[1])
            self.l(e.outputs[0], m.inputs[2])
            self.l(m.outputs[0], self.out.inputs['Surface'])

    # ---- the toon ramp -------------------------------------------------
    def _normal(self, normal):
        if normal is not None:
            return normal
        return self.n('ShaderNodeNewGeometry').outputs['Normal']

    def light(self, normal=None):
        """clean analytic lambert (no shadow-map noise)."""
        N = self._normal(normal)
        d = self.vmath('DOT_PRODUCT', N, tuple(SUN_DIR))
        return self.math('ADD', self.math('MULTIPLY', self.math('MAXIMUM', d, 0.0), 0.85), AMBIENT)

    def spec(self, rough=0.25, normal=None):
        N = self._normal(normal)
        I = self.n('ShaderNodeNewGeometry').outputs['Incoming']
        H = self.vmath('NORMALIZE', self.vmath('ADD', I, tuple(SUN_DIR)))
        d = self.math('MAXIMUM', self.vmath('DOT_PRODUCT', N, H), 0.0)
        return self.math('POWER', d, max(4.0, 2.0 / (rough * rough)))

    def toon(self, base, shade=(0.62, 0.55, 0.74), deep=(0.36, 0.3, 0.5), spec=0.0, spec_edge=0.55,
             rough=0.25, rim=0.0, hi=0.0, normal=None, alpha=None, emit_strength=1.0):
        L = self.light(normal)
        shade_c = self.mix(1.0, base, shade, 'MULTIPLY')
        deep_c = self.mix(1.0, base, deep, 'MULTIPLY')
        c = self.mix(self.step(L, 0.16), deep_c, shade_c)
        c = self.mix(self.step(L, 0.42), c, base)
        if hi:
            c = self.mix(self.math('MULTIPLY', self.step(L, 0.9), hi), c, self.mix(0.45, base, (1, 1, 1)))
        if spec:
            sp = self.step(self.spec(rough, normal), spec_edge)
            c = self.mix(self.math('MULTIPLY', sp, spec), c, (1.0, 0.98, 0.94))
        if rim:
            lw = self.n('ShaderNodeLayerWeight')
            lw.inputs['Blend'].default_value = 0.35
            r = self.math('MULTIPLY', self.step(lw.outputs['Facing'], 0.72), self.step(L, 0.3))
            c = self.mix(self.math('MULTIPLY', r, rim), c, (1.0, 0.86, 0.6), 'SCREEN')
        self.emit(c, emit_strength, alpha)
        return c


def toon_mat(name, base, **kw):
    t = NT(name)
    t.toon(base, **kw)
    return t.mat


def flat_mat(name, col, strength=1.0):
    t = NT(name)
    t.emit(col, strength)
    return t.mat


def outline_mat():
    global _outline_mat
    if _outline_mat is None:
        t = NT("Outline")
        t.emit(OUTLINE_COL)
        t.mat.use_backface_culling = True
        _outline_mat = t.mat
    return _outline_mat


def outline(obj, thickness=0.0011, even=True):
    n = len(obj.data.materials)
    if n == 0:
        obj.data.materials.append(flat_mat("tmp", (1, 0, 1)))
        n = 1
    obj.data.materials.append(outline_mat())
    sol = obj.modifiers.new("outline", 'SOLIDIFY')
    sol.thickness = thickness
    sol.offset = 1.0
    sol.use_flip_normals = True
    sol.use_rim = False
    sol.material_offset = n
    sol.use_even_offset = even
    return sol


def assign(obj, mat, line=0.0011):
    obj.data.materials.append(mat)
    if line:
        outline(obj, line)
    return obj


# ------------------------------------------------------------------ world, light, camera
def world_light(sun_dir=(-0.45, 0.35, 1.0), strength=3.3, ambient=0.18, bg=(0.10, 0.105, 0.12)):
    s = bpy.context.scene
    w = bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    lp = nt.nodes.new('ShaderNodeLightPath')
    amb = nt.nodes.new('ShaderNodeBackground'); amb.inputs[0].default_value = (1, 1, 1, 1); amb.inputs[1].default_value = ambient
    cam = nt.nodes.new('ShaderNodeBackground'); cam.inputs[0].default_value = (*bg, 1); cam.inputs[1].default_value = 1.0
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(amb.outputs[0], mx.inputs[1])
    nt.links.new(cam.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])
    global SUN_DIR
    SUN_DIR = Vector(sun_dir).normalized()
    ld = bpy.data.lights.new("Sun", 'SUN')
    ld.use_shadow = False
    ld.energy = strength
    ld.angle = math.radians(1.5)
    o = link(bpy.data.objects.new("Sun", ld))
    o.rotation_euler = Vector(sun_dir).to_track_quat('Z', 'Y').to_euler()
    return o


def camera(name, path, target_path, lens=40, sensor=36):
    tgt = link(bpy.data.objects.new(name + "Tgt", None))
    for f, p in target_path:
        key(tgt, 'location', f, p)
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = sensor
    cd.clip_start = 0.01
    cam = link(bpy.data.objects.new(name, cd))
    for f, p in path:
        key(cam, 'location', f, p)
    c = cam.constraints.new('TRACK_TO')
    c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'
    return cam


def render_settings(res=960, samples=4):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.eevee.taa_render_samples = samples
    s.eevee.shadow_ray_count = 1
    s.eevee.shadow_step_count = 2
    s.render.resolution_x = s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.film_transparent = False
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.render.image_settings.file_format = 'PNG'
    s.render.filter_size = 1.2
    s.frame_step = 2  # animate "on twos"


# ------------------------------------------------------------------ props
def ground(col=(0.105, 0.11, 0.125), z=-0.03, size=6):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    g = active(); g.name = "Ground"
    g.scale = (0.5, 1, 1)
    t = NT("Ground")
    co = t.coord('Object')
    nz = t.noise(co, 1.5, 3.0)
    base = t.mix(t.mrange(nz, 0.35, 0.65), col, tuple(c * 1.18 for c in col))
    # painterly brush streaks
    st = t.noise(t.vmath('MULTIPLY', co, (6.0, 40.0, 1.0)), 2.0, 2.0)
    base = t.mix(t.math('MULTIPLY', t.step(st, 0.62), 0.25), base, tuple(c * 1.35 for c in col))
    t.toon(base, shade=(0.55, 0.55, 0.7), deep=(0.5, 0.5, 0.65))
    g.data.materials.append(t.mat)
    return g


R_FLAT, R_RIM, H_RIM = 0.118, 0.142, 0.040


def pan_floor(r):
    if r <= R_FLAT:
        return 0.0
    t = min(1.0, (r - R_FLAT) / (R_RIM - R_FLAT))
    return H_RIM * (t ** 1.6)


def pan(handle_angle=195):
    prof = [(R_FLAT * i / 10, 0.0) for i in range(11)]
    prof += [(R_FLAT + (R_RIM - R_FLAT) * i / 10, pan_floor(R_FLAT + (R_RIM - R_FLAT) * i / 10)) for i in range(1, 11)]
    cx, cz, rr = R_RIM + 0.004, H_RIM, 0.004
    prof += [(cx + rr * math.cos(math.pi - math.pi * i / 6), cz + rr * math.sin(math.pi - math.pi * i / 6)) for i in range(1, 7)]
    prof += [(R_RIM + 0.004, H_RIM - 0.01), (R_RIM - 0.006, 0.012), (0.124, -0.006), (0.06, -0.009), (0.0, -0.009)]
    SEG = 96
    P = len(prof)
    verts, faces = [], []
    for sgi in range(SEG):
        a = 2 * math.pi * sgi / SEG
        verts += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for sgi in range(SEG):
        s2 = (sgi + 1) % SEG
        for p in range(P - 1):
            faces.append((sgi * P + p, s2 * P + p, s2 * P + p + 1, sgi * P + p + 1))
    pn = mesh_obj("Pan", verts, faces)
    bm = bmesh.new(); bm.from_mesh(pn.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(pn.data); bm.free()
    t = NT("PanMat")
    co = t.coord('Object')
    r = t.vmath('LENGTH', t.vmath('MULTIPLY', co, (1, 1, 0)))
    inside = t.math('LESS_THAN', r, R_FLAT + 0.004)
    nz = t.noise(co, 30.0, 2.0)
    base = t.mix(t.mrange(nz, 0.3, 0.7), (0.075, 0.075, 0.085), (0.12, 0.12, 0.135))
    # oil speckles like the reference
    vd = t.voronoi(co, 95.0)
    speck = t.math('MULTIPLY', t.math('LESS_THAN', vd, 0.07), t.step(t.noise(co, 14.0), 0.52))
    base = t.mix(t.math('MULTIPLY', speck, inside), base, (0.85, 0.85, 0.82))
    # glossy oil sheen streaks
    sheen = t.math('MULTIPLY', t.step(t.noise(t.vmath('MULTIPLY', co, (3, 9, 1)), 5.0, 2.0), 0.64), inside)
    base = t.mix(t.math('MULTIPLY', sheen, 0.5), base, (0.32, 0.32, 0.34))
    t.toon(base, spec=0.55, spec_edge=0.93, rough=0.12, shade=(0.6, 0.6, 0.72), deep=(0.45, 0.45, 0.6), rim=0.35)
    pn.data.materials.append(t.mat)
    outline(pn, 0.0016)
    # handle
    bpy.ops.mesh.primitive_cube_add(size=1)
    h = active(); h.name = "Handle"
    h.scale = (0.17, 0.026, 0.012)
    a = math.radians(handle_angle)
    d = R_RIM + 0.088
    h.location = (d * math.cos(a), d * math.sin(a), H_RIM - 0.004)
    h.rotation_euler = (0, math.radians(8) * (1 if math.cos(a) < 0 else -1), a)
    bv = h.modifiers.new("bev", 'BEVEL'); bv.width = 0.006; bv.segments = 3
    h.data.materials.append(t.mat)
    outline(h, 0.0016)
    return pn


def fire_ring(r_in=0.13, r_out=0.25, z=-0.028, seed=0.0, intensity=1.0):
    SEG, RING = 160, 10
    verts, faces, uvs = [], [], []
    for i in range(RING + 1):
        for j in range(SEG + 1):
            a = 2 * math.pi * j / SEG
            r = r_in + (r_out - r_in) * i / RING
            verts.append((r * math.cos(a), r * math.sin(a), z))
            uvs.append((j / SEG, i / RING))
    W = SEG + 1
    for i in range(RING):
        for j in range(SEG):
            faces.append((i * W + j, i * W + j + 1, (i + 1) * W + j + 1, (i + 1) * W + j))
    ob = mesh_obj("FireRing", verts, faces, smooth=False)
    uvl = ob.data.uv_layers.new(name="UVMap")
    for poly in ob.data.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[ob.data.loops[li].vertex_index]
    t = NT("Fire")
    co = t.coord('Object')
    rad = t.vmath('LENGTH', t.vmath('MULTIPLY', co, (1, 1, 0)))
    v = t.mrange(rad, r_in, r_out)          # 0 inner .. 1 outer
    time_w = t.value([(1, seed), (bpy.context.scene.frame_end, seed + 9.0)])
    # flame tongues: noise sampled on the unit circle, stretched outward over time
    dirn = t.vmath('NORMALIZE', t.vmath('MULTIPLY', co, (1, 1, 0)))
    n1 = t.noise(t.vmath('ADD', t.vmath('MULTIPLY', dirn, 2.2), t.vmath('MULTIPLY', co, (9, 9, 0))), 2.4, 4.0, w=time_w, rough=0.6)
    tongues = t.math('ADD', t.math('ADD', t.math('MULTIPLY', n1, 1.1), 0.12), t.math('MULTIPLY', v, -1.0))
    edge_outer = t.step(tongues, 0.18)
    edge_mid = t.step(tongues, 0.36)
    edge_core = t.step(tongues, 0.55)
    col = t.mix(edge_mid, (0.78, 0.13, 0.06), (1.0, 0.36, 0.12))
    col = t.mix(edge_core, col, (1.0, 0.72, 0.35))
    # embers
    emb = t.math('MULTIPLY', t.math('LESS_THAN', t.voronoi(t.vmath('ADD', co, t.vmath('MULTIPLY', dirn, t.math('MULTIPLY', time_w, -0.004))), 60.0), 0.05),
                 t.math('MULTIPLY', t.step(v, 0.45), t.step(t.noise(co, 9.0, w=time_w), 0.6)))
    alpha = t.math('MAXIMUM', edge_outer, emb)
    col = t.mix(emb, col, (1.0, 0.6, 0.3))
    t.emit(col, 1.25 * intensity, alpha)
    ob.data.materials.append(t.mat)
    ob.visible_shadow = False
    # soft glow halo underneath (stepped bands, anime style)
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=r_out + 0.06, fill_type='NGON', location=(0, 0, z - 0.0015))
    g = active(); g.name = "FireGlow"
    tg = NT("FireGlow")
    rr = tg.vmath('LENGTH', tg.vmath('MULTIPLY', tg.coord('Object'), (1, 1, 0)))
    vv = tg.mrange(rr, r_in, r_out + 0.06)
    nzg = tg.noise(tg.coord('Object'), 6.0, 2.0, w=tg.value([(1, 0), (bpy.context.scene.frame_end, 4)]))
    vv = tg.math('ADD', vv, tg.math('MULTIPLY', nzg, 0.18))
    band1 = tg.math('LESS_THAN', vv, 0.62)
    band2 = tg.math('LESS_THAN', vv, 0.82)
    c = tg.mix(band1, (0.20, 0.10, 0.10), (0.36, 0.12, 0.08))
    tg.emit(c, intensity, band2)
    g.data.materials.append(tg.mat)
    g.visible_shadow = False
    return ob


def bubble_mesh():
    if "BubbleMesh" in bpy.data.meshes:
        return bpy.data.meshes["BubbleMesh"]
    me = bpy.data.meshes.new("BubbleMesh")
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=False, radius=1.0, segments=14)
    ring = bmesh.ops.extrude_edge_only(bm, edges=bm.edges[:])
    for v in [e for e in ring['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co *= 0.62
    bm.to_mesh(me); bm.free()
    me.materials.append(flat_mat("BubbleMat", (0.95, 0.94, 0.9)))
    return me


def bubbles(points, f_end, size=0.0018, start=1, rate=(6, 16)):
    """points: list of (x, y, z, start_frame). Little white rings that grow and pop."""
    me = bubble_mesh()
    for (x, y, z, st) in points:
        o = link(bpy.data.objects.new("bub", me))
        o.location = (x, y, z)
        o.visible_shadow = False
        f = max(start, st) + random.randint(0, 10)
        key(o, 'scale', 1, (0, 0, 0))
        if f > 1:
            key(o, 'scale', f, (0, 0, 0))
        while f < f_end:
            per = random.randint(*rate)
            s = size * random.uniform(0.5, 1.0)
            key(o, 'scale', f + per - 2, (s, s, s))
            key(o, 'scale', f + per, (0, 0, 0))
            f += per + random.randint(0, 5)


def droplet_burst(center, f0, n=10, speed=(0.4, 0.9), col=(1.0, 0.95, 0.8), size=0.0018, spread=0.3, z0=0.004):
    me = bpy.data.meshes.get("DropMesh")
    if me is None:
        me = bpy.data.meshes.new("DropMesh")
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0); bm.to_mesh(me); bm.free()
        me.materials.append(flat_mat("DropMat", col))
    g = 9.81
    for _ in range(n):
        o = link(bpy.data.objects.new("drop", me))
        o.visible_shadow = False
        vx, vy = random.uniform(-spread, spread), random.uniform(-spread, spread)
        vz = random.uniform(*speed)
        sz = size * random.uniform(0.5, 1.0)
        key(o, 'scale', 1, (0, 0, 0))
        key(o, 'scale', max(1, f0 - 1), (0, 0, 0))
        life = max(3, int(2 * vz / g * FPS))
        for i in range(0, life + 1, 1):
            t = i / FPS
            key(o, 'location', f0 + i, (center[0] + vx * t, center[1] + vy * t, z0 + vz * t - 0.5 * g * t * t))
        key(o, 'scale', f0, (sz, sz, sz))
        key(o, 'scale', f0 + life, (sz, sz, sz))
        key(o, 'scale', f0 + life + 1, (0, 0, 0))


def steam(cam, spots, f_end, strength_keys=None, col=(0.95, 0.95, 0.97)):
    for k, (x, y, z, w, h) in enumerate(spots):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z + h / 2))
        p = active(); p.name = f"Steam{k}"
        p.scale = (w, h, 1)
        c = p.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
        t = NT(f"Steam{k}")
        g = t.coord('Generated')
        sx = t.sep(g)
        rise = t.value([(1, 0.0), (f_end, f_end / 60.0)])
        vec = t.vmath('ADD', t.vmath('MULTIPLY', g, (1.6, 1.0, 0)), t.vmath('MULTIPLY', (0, -1, 0), rise))
        nzv = t.noise(vec, 2.4, 3.0, w=t.value([(1, k * 3.1), (f_end, k * 3.1 + f_end / 120.0)]), rough=0.5)
        vmask = t.math('MULTIPLY', t.mrange(sx[1], 0.0, 0.35), t.mrange(sx[1], 1.0, 0.55))
        hmask = t.mrange(t.math('ABSOLUTE', t.math('SUBTRACT', sx[0], 0.5)), 0.5, 0.1)
        st = t.value(strength_keys or [(1, 1.0)])
        d = t.math('MULTIPLY', t.math('MULTIPLY', t.math('MULTIPLY', nzv, vmask), hmask), st)
        a1 = t.step(d, 0.36)
        a2 = t.step(d, 0.46)
        alpha = t.math('MULTIPLY', a1, 0.22)
        alpha = t.math('ADD', alpha, t.math('MULTIPLY', a2, 0.18))
        t.emit(col, 1.0, alpha)
        t.mat.surface_render_method = 'BLENDED'
        p.data.materials.append(t.mat)
        p.visible_shadow = False


# ------------------------------------------------------------------ tongs
def tongs():
    root = link(bpy.data.objects.new("Tongs", None))
    hinge = link(bpy.data.objects.new("TongsHinge", None))
    hinge.parent = root
    hinge.location = (0.24, 0, 0)
    silver = toon_mat("Steel", (0.72, 0.74, 0.78), spec=0.9, spec_edge=0.45, rough=0.2, shade=(0.55, 0.58, 0.7))
    grip = toon_mat("Grip", (0.12, 0.12, 0.13), spec=0.6)
    arms = []
    for sgn in (1, -1):
        piv = link(bpy.data.objects.new("TongArmPivot", None))
        piv.parent = hinge
        bpy.ops.mesh.primitive_cube_add(size=1)
        a = active(); a.name = "TongArm"
        a.scale = (0.24, 0.015, 0.004)
        a.location = (-0.12, 0, sgn * 0.0)
        bv = a.modifiers.new("bev", 'BEVEL'); bv.width = 0.001; bv.segments = 2
        a.data.materials.append(silver)
        outline(a, 0.0009)
        a.parent = piv
        # scalloped tip
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.009, depth=0.004)
        tp = active(); tp.name = "TongTip"
        tp.rotation_euler = (math.radians(90), 0, 0)
        tp.location = (-0.235, 0, 0)
        tp.data.materials.append(silver)
        outline(tp, 0.0009)
        tp.parent = piv
        # rubber grip
        bpy.ops.mesh.primitive_cube_add(size=1)
        gp = active(); gp.scale = (0.07, 0.012, 0.004); gp.location = (-0.04, 0, 0)
        gp.data.materials.append(grip); outline(gp, 0.0009); gp.parent = piv
        arms.append((piv, sgn))
    return root, arms


def tongs_open(arms, frame, amount):
    """amount: half-gap at the tips in metres."""
    ang = math.atan2(amount, 0.235)
    for piv, sgn in arms:
        piv.rotation_euler = (0, 0, -sgn * ang)
        piv.keyframe_insert('rotation_euler', frame=frame)
        # move arm sideways so tips are separated
    return ang


def herb_bits(n, area_fn, f0, f1, col=(0.25, 0.62, 0.22), size=(0.004, 0.0012), name="Herb", zfn=None, fall=0.25):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me); bm.free()
    mat = toon_mat(name + "Mat", col)
    me.materials.append(mat)
    objs = []
    for _ in range(n):
        o = link(bpy.data.objects.new(name, me))
        x, y = area_fn()
        z = zfn(x, y) if zfn else 0.003
        f = random.randint(f0, f1)
        o.scale = (size[0] * random.uniform(0.6, 1.2), size[1], size[1] * 0.6)
        o.rotation_euler = (random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6))
        key(o, 'location', f, (x + random.uniform(-0.02, 0.02), y + random.uniform(-0.02, 0.02), z + fall))
        key(o, 'rotation_euler', f)
        o.rotation_euler = (0, 0, random.uniform(0, 6))
        key(o, 'location', f + 9, (x, y, z))
        key(o, 'rotation_euler', f + 9)
        visible_between([o], f)
        objs.append(o)
    return objs


def knife(name="Knife", length=0.17, height=0.036):
    """Chef knife. Origin at the blade's edge midpoint; blade lies in the local XZ plane, edge along -Z... edge on local z=0."""
    root = link(bpy.data.objects.new(name, None))
    pts = [(0, 0), (length, 0.0), (length + 0.02, 0.012), (length, height * 0.95), (0, height)]
    n = len(pts)
    vs = [(x, 0.0, z) for x, z in pts] + [(x, 0.0012, z) for x, z in pts]
    fs = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    blade = mesh_obj(name + "Blade", vs, fs, smooth=False)
    assign(blade, toon_mat(name + "BladeMat", (0.8, 0.82, 0.86), spec=1.0, spec_edge=0.4, rough=0.25, shade=(0.62, 0.64, 0.76)), 0.0009)
    blade.parent = root
    blade.location = (-length * 0.55, -0.0006, 0)
    bpy.ops.mesh.primitive_cube_add(size=1)
    hd = active(); hd.scale = (0.10, 0.014, 0.024); hd.location = (-length * 0.55 - 0.05, 0, height * 0.6)
    bv = hd.modifiers.new("bev", 'BEVEL'); bv.width = 0.005; bv.segments = 3
    assign(hd, toon_mat(name + "HandleMat", (0.16, 0.10, 0.07), spec=0.5), 0.001)
    hd.parent = root
    return root


def board(center=(0, 0), size=(0.36, 0.24), top=-0.008, thick=0.022):
    bpy.ops.mesh.primitive_cube_add(size=1)
    bd = active(); bd.name = "Board"
    bd.scale = (size[0], size[1], thick)
    bd.location = (center[0], center[1], top - thick / 2)
    bv = bd.modifiers.new("bev", 'BEVEL'); bv.width = 0.008; bv.segments = 3
    t = NT("Wood")
    wv = t.n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y')
    wv.inputs['Scale'].default_value = 3.0
    wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 2.0
    t.l(t.coord('Object'), wv.inputs['Vector'])
    c = t.mix(t.step(wv.outputs['Fac'], 0.6), (0.72, 0.46, 0.26), (0.62, 0.38, 0.2))
    t.toon(c, shade=(0.7, 0.6, 0.7))
    assign(bd, t.mat, 0.0016)
    return bd


def backdrop(y=0.7, glow_center=(0.0, 0.12), glow_col=(0.55, 0.2, 0.1), width=3.0):
    """vertical painted backdrop with stepped warm glow rings (anime aura)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y, 0.5), rotation=(math.radians(90), 0, 0))
    p = active(); p.name = "Backdrop"
    p.scale = (width, 1.2, 1)
    t = NT("Backdrop")
    co = t.coord('Object')
    x, yy, z = t.sep(co)
    wpos = t.vmath('MULTIPLY', co, (width, 1.2, 1))
    d = t.vmath('LENGTH', t.vmath('SUBTRACT', t.vmath('MULTIPLY', wpos, (1, 1, 0)), (glow_center[0], glow_center[1] - 0.5, 0)))
    nz = t.noise(co, 4.0, 2.0, w=t.value([(1, 0), (bpy.context.scene.frame_end, 3)]))
    d = t.math('ADD', d, t.math('MULTIPLY', nz, 0.08))
    base = (0.10, 0.105, 0.12)
    c = t.mix(t.math('LESS_THAN', d, 0.42), base, tuple(0.5 * a + 0.5 * b for a, b in zip(base, glow_col)))
    c = t.mix(t.math('LESS_THAN', d, 0.28), c, glow_col)
    c = t.mix(t.math('LESS_THAN', d, 0.15), c, tuple(min(1, g * 1.35) for g in glow_col))
    t.emit(c)
    p.data.materials.append(t.mat)
    p.visible_shadow = False
    return p


def sparkles(points, f_end, col=(1.0, 0.97, 0.85), size=0.008, cam=None):
    me = bpy.data.meshes.get("SparkMesh")
    if me is None:
        vs, fs = [(0, 0, 0)], []
        for i in range(8):
            a = math.pi * 2 * i / 8
            r = 1.0 if i % 2 == 0 else 0.22
            vs.append((r * math.cos(a), r * math.sin(a), 0))
        for i in range(8):
            fs.append((0, 1 + i, 1 + (i + 1) % 8))
        me = bpy.data.meshes.new("SparkMesh")
        me.from_pydata(vs, [], fs)
        me.materials.append(flat_mat("Spark", col, 1.0))
    for (x, y, z, f0) in points:
        o = link(bpy.data.objects.new("spark", me))
        o.location = (x, y, z)
        if cam:
            c = o.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
        key(o, 'scale', 1, (0, 0, 0))
        f = f0
        while f < f_end - 10:
            key(o, 'scale', f, (0, 0, 0))
            s = size * random.uniform(0.6, 1.0)
            key(o, 'scale', f + 5, (s, s, s))
            key(o, 'scale', f + 10, (0, 0, 0))
            f += random.randint(20, 40)
