# Executed inside build.py (shares its globals: human, eyes, rig, EYE, blo, bhi, args).
import random

def clay_material():
    m = bpy.data.materials.new("Clay"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.62, 0.6, 0.58, 1)
    b.inputs["Roughness"].default_value = 0.55
    return m

def setup_world():
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "MULTIPLE_SCATTERING"
    except Exception:
        pass
    sky.sun_elevation = math.radians(25); sky.sun_rotation = math.radians(200)
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.02

def area(name, loc, target, size, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "AREA"); d.size = size; d.energy = energy; d.color = color
    d.shape = "DISK"
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o

def setup_lights():
    e = EYE
    area("Key", e + Vector((-0.9, -1.3, 0.55)), e, 1.2, 75, (1.0, 0.95, 0.88))
    area("Fill", e + Vector((1.3, -1.1, 0.0)), e, 2.0, 7, (0.9, 0.95, 1.0))
    area("Rim", e + Vector((0.7, 1.1, 0.5)), e, 0.8, 45, (1.0, 0.9, 0.8))
    area("Kick", e + Vector((-0.8, 1.0, 0.2)), e, 0.6, 18, (0.95, 0.97, 1.0))
    # backdrop
    # curved cyclorama backdrop behind / under her
    import bmesh
    me = bpy.data.meshes.new("Backdrop"); bm = bmesh.new()
    prof = [(y, 0.0) for y in (-6, -2, 0, 1.0)] + [(1.0 + 0.8*math.sin(a), 0.8 - 0.8*math.cos(a)) for a in [i*math.pi/2/8 for i in range(1, 9)]] + [(1.8, 6.0)]
    rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-8, 8)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i+1], rows[0][i+1]))
    bm.to_mesh(me); bm.free()
    bd = bpy.data.objects.new("Backdrop", me); bpy.context.scene.collection.objects.link(bd)
    bd.location = (0, 0.6, blo.z)
    for p in me.polygons: p.use_smooth = True
    m = bpy.data.materials.new("Backdrop"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.2, 0.21, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    bd.data.materials.append(m)

def camera(name, loc, target, lens):
    c = bpy.data.cameras.new(name); c.lens = lens
    c.dof.use_dof = True; c.dof.aperture_fstop = 2.8
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    c.dof.focus_distance = (Vector(target) - Vector(loc)).length
    return o

def setup_cameras():
    e = EYE
    cams = {}
    cams["front"] = camera("CamFront", e + Vector((0, -1.25, 0.0)), e + Vector((0, 0, -0.05)), 85)
    cams["threeq"] = camera("CamThreeQ", e + Vector((-0.85, -0.95, 0.05)), e + Vector((0, 0, -0.06)), 85)
    mid = (blo + bhi) / 2
    cams["body"] = camera("CamBody", Vector((0.0, -4.3, mid.z + 0.1)), Vector((0, 0, mid.z)), 50)
    cams["body"].data.dof.aperture_fstop = 8
    return cams

def render_settings():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = int(args.res * 0.8); sc.render.resolution_y = args.res
    sc.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            sc.view_settings.look = look; break
        except TypeError:
            pass
    sc.render.image_settings.file_format = "PNG"

if args.stage == "clay":
    cm = clay_material()
    for o in (human,):
        o.data.materials.clear(); o.data.materials.append(cm)
else:
    exec(open(os.path.join(HERE, "materials.py")).read())
exec(open(os.path.join(HERE, "pose.py")).read())
if args.stage != "clay":
    for f in ("clothes.py", "hair.py"):
        if os.path.exists(os.path.join(HERE, f)):
            exec(open(os.path.join(HERE, f)).read())

setup_world(); setup_lights(); CAMS = setup_cameras(); render_settings()

def render_shots():
    sc = bpy.context.scene
    for nm in filter(None, os.environ.get("HIDE", "").split(",")):
        bpy.data.objects[nm].hide_render = True
    for s in args.shots.split(","):
        sc.camera = CAMS[s]
        sc.render.filepath = os.path.join(args.out, f"{args.stage}_{s}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath)
