"""Hyper-real spinning CD in a clear jewel case, rendered with Blender Cycles.

Builds the whole scene from code at real-world scale (metres), then renders a
seamless 12 s loop. Run with Blender's Python module (pip install bpy):

    python cd_scene.py --out frames/ [--cover cover.jpg] [--artist "Name"] [--credit "yourname"]
                       [--samples 96] [--res 100] [--frames 1-360] [--save scene.blend]
"""
import argparse, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector

FPS, LOOP = 30, 12
NFRAMES = FPS * LOOP
TURNS = 2  # disc turns per loop

# Real CD proportions (metres)
R_OUT, R_HOLE = 0.060, 0.0075
R_DATA_IN, R_DATA_OUT = 0.0225, 0.0585
DISC_T = 0.0012

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="frames/")
ap.add_argument("--cover", default=None)
ap.add_argument("--artist", default="Peak")
ap.add_argument("--credit", default="yourname")
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--res", type=int, default=100, help="resolution percentage of 1920x1080")
ap.add_argument("--frames", default=f"1-{NFRAMES}")
ap.add_argument("--save", default=None)
ap.add_argument("--still", type=int, default=None, help="render only this frame to <out>/still.png")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_CREDIT = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, NFRAMES


def link(obj, parent=None):
    scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def smooth(obj, angle=35):
    for p in obj.data.polygons:
        p.use_smooth = True
    m = obj.modifiers.new("smooth", "SMOOTH_BY_ANGLE") if hasattr(bpy.types, "SmoothByAngleModifier") else None
    if m is None:
        try:
            obj.data.set_sharp_from_angle(angle=math.radians(angle))
        except Exception:
            pass


# ---------------------------------------------------------------- label texture
def make_label(path_png):
    """RGBA label: RGB = ink colour, A = ink coverage (0 = bare mirror)."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    N = 2048
    C = N / 2
    U = C  # pixels per disc radius (texture spans the full disc)
    if args.cover and os.path.exists(args.cover):
        art = Image.open(args.cover).convert("L").resize((N, N))
    else:  # original placeholder art: soft abstract shapes
        art = Image.new("L", (N, N), 0)
        d = ImageDraw.Draw(art)
        for i in range(N):
            v = int(70 + 160 * i / N)
            d.line([(0, i), (N, i)], fill=v)
        rng = np.random.default_rng(3)
        for i in range(10):
            x, y = rng.uniform(0, N, 2)
            rx, ry = rng.uniform(N * 0.12, N * 0.3), rng.uniform(N * 0.05, N * 0.14)
            layer = Image.new("L", (N, N), 0)
            ImageDraw.Draw(layer).ellipse([x - rx, y - ry, x + rx, y + ry], fill=255)
            layer = layer.rotate(rng.uniform(0, 180), center=(x, y)).filter(ImageFilter.GaussianBlur(N * 0.01))
            tone = Image.new("L", (N, N), 25 if i % 2 else 245)
            art = Image.composite(tone, art, layer.point(lambda p: int(p * 0.55)))
    a = np.asarray(art, dtype=np.float32) / 255.0
    a = np.clip((a - 0.5) * 1.3 + 0.5, 0, 1)
    ink = np.power(1 - a, 1.5) * 0.8
    rgba = np.zeros((N, N, 4), np.float32)
    rgba[..., 0:3] = 0.035
    rgba[..., 3] = ink
    # artist name, curved, red
    txt = Image.new("L", (N, N), 0)
    td = ImageDraw.Draw(txt)
    text = args.artist.upper()
    short = len(text) <= 6  # short names print bigger and more spaced out
    font = ImageFont.truetype(FONT_BOLD, int(U * (0.22 if short else 0.15)))
    rr, step = U * (0.77 if short else 0.79), (0.21 if short else 0.12)
    span = step * len(text)
    for i, ch in enumerate(text):
        an = -math.pi / 2 - span / 2 + step * (i + 0.5)
        glyph = Image.new("L", (int(U * 0.3), int(U * 0.3)), 0)
        ImageDraw.Draw(glyph).text((glyph.width / 2, glyph.height / 2), ch, font=font, fill=255, anchor="mm")
        glyph = glyph.rotate(-math.degrees(an + math.pi / 2), resample=Image.BICUBIC)
        cx, cy = C + math.cos(an) * rr, C + math.sin(an) * rr
        txt.paste(glyph, (int(cx - glyph.width / 2), int(cy - glyph.height / 2)), glyph)
    t = np.asarray(txt, dtype=np.float32) / 255.0
    red = np.array([0.62, 0.09, 0.11], np.float32)
    rgba[..., 0:3] = rgba[..., 0:3] * (1 - t[..., None]) + red * t[..., None]
    rgba[..., 3] = np.maximum(rgba[..., 3], t * 0.97)
    Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(path_png)


# ---------------------------------------------------------------- node helpers
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def principled(nt, **kw):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return b


def math_node(nt, op, a=None, b=None, va=0.0, vb=0.0):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.inputs[0].default_value, n.inputs[1].default_value = va, vb
    if a is not None:
        nt.links.new(a, n.inputs[0])
    if b is not None:
        nt.links.new(b, n.inputs[1])
    return n.outputs[0]


# ---------------------------------------------------------------- materials
def glass_material(name, ior=1.55, rough=0.0, tint=(0.97, 0.99, 0.99, 1)):
    m, nt, out = new_mat(name)
    b = principled(nt, **{"Base Color": tint, "Transmission Weight": 1.0, "IOR": ior, "Roughness": rough})
    # micro-scuffs: tiny roughness variation so reflections are not CG-perfect
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 900.0
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.55, 0.8
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = rough, rough + 0.035
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], b.inputs["Roughness"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def disc_material(label_path):
    m, nt, out = new_mat("Disc")
    L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # radius from the disc centre (object space)
    flat = nt.nodes.new("ShaderNodeVectorMath"); flat.operation = "MULTIPLY"
    flat.inputs[1].default_value = (1, 1, 0)
    L.new(tc.outputs["Object"], flat.inputs[0])
    rlen = nt.nodes.new("ShaderNodeVectorMath"); rlen.operation = "LENGTH"
    L.new(flat.outputs[0], rlen.inputs[0])
    r = rlen.outputs["Value"]
    data_mask = math_node(nt, "MULTIPLY",
                          math_node(nt, "GREATER_THAN", r, None, vb=R_DATA_IN),
                          math_node(nt, "LESS_THAN", r, None, vb=R_DATA_OUT))
    # top face only gets the print
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Normal"], sep.inputs[0])
    top = math_node(nt, "GREATER_THAN", sep.outputs["Z"], None, vb=0.5)
    # label texture, mapped across the disc diameter
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / (2 * R_OUT), 1 / (2 * R_OUT), 1)
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(label_path)
    img.image.alpha_mode = "CHANNEL_PACKED"
    img.interpolation = "Cubic"
    L.new(mp.outputs[0], img.inputs["Vector"])
    ink_amt = math_node(nt, "MULTIPLY", img.outputs["Alpha"], top)
    # mirror: metal, grooves run in circles -> anisotropic, radial highlight streak; thin-film rainbow sheen
    tan = nt.nodes.new("ShaderNodeTangent")
    tan.direction_type, tan.axis = "RADIAL", "Z"
    rings = nt.nodes.new("ShaderNodeTexWave")
    rings.wave_type, rings.rings_direction = "RINGS", "SPHERICAL"
    rings.inputs["Scale"].default_value = 4000.0  # sub-mm groove bands
    rings.inputs["Distortion"].default_value = 0.0
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value, rmap.inputs["To Max"].default_value = 0.055, 0.07
    L.new(tc.outputs["Object"], rings.inputs["Vector"])
    L.new(rings.outputs["Fac"], rmap.inputs["Value"])
    mirror = principled(nt, **{"Base Color": (0.93, 0.93, 0.95, 1), "Metallic": 1.0, "Roughness": 0.06,
                               "Anisotropic": 0.9, "Thin Film Thickness": 520.0, "Thin Film IOR": 1.6})
    L.new(tan.outputs[0], mirror.inputs["Tangent"])
    L.new(rmap.outputs["Result"], mirror.inputs["Roughness"])
    ink = principled(nt, **{"Roughness": 0.38, "Coat Weight": 0.6, "Coat Roughness": 0.08})
    L.new(img.outputs["Color"], ink.inputs["Base Color"])
    printed = nt.nodes.new("ShaderNodeMixShader")
    L.new(ink_amt, printed.inputs[0]); L.new(mirror.outputs[0], printed.inputs[1]); L.new(ink.outputs[0], printed.inputs[2])
    # clear polycarbonate for the hub and rim
    poly = principled(nt, **{"Base Color": (0.98, 0.98, 0.98, 1), "Transmission Weight": 1.0, "IOR": 1.58, "Roughness": 0.03})
    surf = nt.nodes.new("ShaderNodeMixShader")
    L.new(data_mask, surf.inputs[0]); L.new(poly.outputs[0], surf.inputs[1]); L.new(printed.outputs[0], surf.inputs[2])
    L.new(surf.outputs[0], out.inputs["Surface"])
    return m


def emission_material(name, strength, color=(1, 1, 1, 1)):
    m, nt, out = new_mat(name)
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = color
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- geometry
def annulus(name, r_in, r_out, thick, seg=256):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for r in (r_in, r_out):
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), -thick / 2)) for i in range(seg)]
        rings.append(ring)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    ret = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, vec=(0, 0, thick), verts=[v for v in ret["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    return obj


def rounded_box(name, size, loc, bevel, mat, parent):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    bv = obj.modifiers.new("bevel", "BEVEL")
    bv.width = min(bevel, min(size) * 0.45)
    bv.segments = 4
    bv.limit_method = "NONE"
    obj.data.materials.append(mat)
    smooth(obj)
    return link(obj, parent)


def cylinder(name, r, depth, loc, rot, mat, parent, seg=64, bevel=0.0003):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=depth)
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = loc, rot
    bv = obj.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 3; bv.limit_method = "ANGLE"
    obj.data.materials.append(mat)
    smooth(obj)
    return link(obj, parent)


# ---------------------------------------------------------------- build
os.makedirs(args.out, exist_ok=True)
label_png = os.path.join(os.path.abspath(args.out), "_label.png")
make_label(label_png)

glass = glass_material("CaseGlass")
rig = link(bpy.data.objects.new("Rig", None))

W, H, D = 0.134, 0.134, 0.0105
t = 0.0012
zb, zf = -D / 2, D / 2
# tray + walls
rounded_box("Tray", (W, H, 0.0014), (0, 0, zb), 0.0006, glass, rig)
rounded_box("WallR", (t, H, D * 0.72), (W / 2 - t / 2, 0, zb + D * 0.36), 0.0004, glass, rig)
rounded_box("WallT", (W, t, D * 0.72), (0, H / 2 - t / 2, zb + D * 0.36), 0.0004, glass, rig)
rounded_box("WallB", (W, t, D * 0.72), (0, -H / 2 + t / 2, zb + D * 0.36), 0.0004, glass, rig)
# spine + hinge knuckles + inner rail
rounded_box("Spine", (0.0045, H, D), (-W / 2 + 0.00225, 0, 0), 0.0012, glass, rig)
for y in (H * 0.37, -H * 0.37):
    cylinder("Hinge", 0.0021, 0.016, (-W / 2 + 0.0022, y, zf - 0.0008), (math.pi / 2, 0, 0), glass, rig)
rounded_box("Rail", (0.0012, H * 0.92, D * 0.6), (-W / 2 + 0.009, 0, zb + D * 0.3), 0.0004, glass, rig)
# corner tabs that hold the lid shut
for sx, sy in ((1, 1), (1, -1)):
    rounded_box("Tab", (0.007, 0.007, 0.0016), (sx * (W / 2 - 0.005), sy * (H / 2 - 0.005), zf - 0.0018), 0.0005, glass, rig)
# spindle rosette
disc_cx = 0.0015
cylinder("RosetteBase", R_DATA_IN * 0.98, 0.0008, (disc_cx, 0, zb + 0.0011), (0, 0, 0), glass, rig, seg=128)
for i in range(12):
    a = 2 * math.pi * i / 12
    tooth = rounded_box("Tooth", (0.0022, 0.0038, 0.0034), (disc_cx + math.cos(a) * R_HOLE * 0.78, math.sin(a) * R_HOLE * 0.78, zb + 0.0028), 0.0005, glass, rig)
    tooth.rotation_euler = (0, 0, a + math.pi / 2)
# lid with lips
rounded_box("Lid", (W - 0.0004, H - 0.0004, 0.0016), (0, 0, zf), 0.0007, glass, rig)
for y in (H / 2 - 0.0012, -H / 2 + 0.0012):
    rounded_box("Lip", (W - 0.008, 0.0016, 0.0028), (0.002, y, zf - 0.0018), 0.0005, glass, rig)

# disc
disc = annulus("Disc", R_HOLE, R_OUT, DISC_T)
disc.location = (disc_cx, 0, zb + 0.0042)
bv = disc.modifiers.new("bevel", "BEVEL"); bv.width = 0.0003; bv.segments = 3; bv.limit_method = "ANGLE"
disc.data.materials.append(disc_material(label_png))
smooth(disc)
link(disc, rig)
# credit text, fixed under the case
bpy.ops.object.text_add(location=(0, -H / 2 - 0.016, 0))
credit = bpy.context.object
credit.data.body = args.credit
credit.data.align_x = "CENTER"
credit.data.size = 0.0085
if os.path.exists(FONT_CREDIT):
    credit.data.font = bpy.data.fonts.load(FONT_CREDIT)
credit.data.materials.append(emission_material("Credit", 1.4, (0.85, 0.85, 0.85, 1)))

# ---------------------------------------------------------------- lights (studio softboxes on black)
def area(name, size, loc, power, look=(0, 0, 0), color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size, ld.size_y = size
    ld.energy = power; ld.color = color
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    d = Vector(look) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob

area("Key", (0.35, 0.5), (-0.55, 0.45, 0.9), 14)          # main softbox, top left
area("Front", (0.25, 1.4), (-0.5, -0.1, 1.6), 3)          # big soft fill behind camera (mirror base)
area("StripR", (0.06, 1.0), (0.55, 0.0, 0.12), 45)        # grazing strips: edge glints
area("StripT", (1.0, 0.06), (0.0, 0.6, 0.08), 40)
area("StripL", (0.06, 1.0), (-0.6, 0.0, 0.1), 6)
area("Rim", (0.3, 0.3), (0.35, 0.4, -0.5), 30)            # from behind, lights the glass through
area("Spot", (0.08, 0.08), (-0.25, 0.25, 1.1), 6)        # small hot source -> crisp streak in the grooves

world = bpy.data.worlds.new("Black"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0

# ---------------------------------------------------------------- camera (CD sits on the right third)
cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 85; cam_d.sensor_width = 36
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6
cam = link(bpy.data.objects.new("Cam", cam_d))
cam.location = (-0.112, 0.004, 0.93)
cam_d.dof.focus_object = rig
scene.camera = cam

# ---------------------------------------------------------------- animation (whole cycles in LOOP s -> seamless)
for f in range(1, NFRAMES + 1):
    tt = (f - 1) / FPS
    w = 2 * math.pi / LOOP
    rig.rotation_euler = (0.05 + 0.06 * math.sin(w * tt + 1.3), -0.34 + 0.1 * math.sin(w * tt), 0)
    rig.location = (0, 0.002 * math.sin(2 * w * tt), 0)
    rig.keyframe_insert("rotation_euler", frame=f)
    rig.keyframe_insert("location", frame=f)
    disc.rotation_euler = (0, 0, -w * TURNS * tt)
    disc.keyframe_insert("rotation_euler", frame=f)

# ---------------------------------------------------------------- render settings
r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, args.res
r.film_transparent = False
cy = scene.cycles
cy.device = "CPU"
cy.samples = args.samples
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.015
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.diffuse_bounces = 24, 12, 24, 2
cy.caustics_reflective = True; cy.caustics_refractive = True
cy.blur_glossy = 0.3
r.use_persistent_data = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -0.8
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
r.image_settings.file_format = "PNG"
r.image_settings.color_depth = "8"

# soft bloom on highlights (compositor)
try:
    tree = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    scene.compositing_node_group = tree
    rl = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
    for k, v in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.6), ("Strength", 0.2), ("Size", 0.6)):
        if k in glare.inputs:
            try: glare.inputs[k].default_value = v
            except Exception: pass
    gout = tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    go = tree.nodes.new("NodeGroupOutput")
    tree.links.new(glare.outputs["Image"], go.inputs[0])
except Exception as e:  # compositor API differs between versions; bloom is optional
    print("bloom skipped:", e)

if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save))

if args.still is not None:
    scene.frame_set(args.still)
    r.filepath = os.path.join(os.path.abspath(args.out), "still.png")
    bpy.ops.render.render(write_still=True)
else:
    a, b = (int(x) for x in args.frames.split("-"))
    scene.frame_start, scene.frame_end = a, b
    r.filepath = os.path.join(os.path.abspath(args.out), "f_")
    bpy.ops.render.render(animation=True)
