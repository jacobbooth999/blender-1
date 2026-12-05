"""Build the influencer character ("Elin") in Blender with MPFB2. See README.md.

Run:  python build.py [--stage clay|full] [--shots front,threeq,body] [--samples N] [--res PX]
Needs what setup.sh installs: bpy 5.3, MPFB2 as extension bl_ext.user_default.mpfb,
MakeHuman high-poly eyes (MH_EYES env var overrides the path).
Env: HAIR_COUNT (default 60000), HAIR_R (strand root radius, m), HIDE (objects to hide in renders).
"""
import os, sys, math, argparse
import bpy, addon_utils

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--stage", default="full")
ap.add_argument("--out", default=os.path.join(HERE, "out"))
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--res", type=int, default=900)
ap.add_argument("--shots", default="front,threeq,body")
ap.add_argument("--no-render", action="store_true")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)

addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
P = "bl_ext.user_default.mpfb"
import importlib
HumanService = importlib.import_module(P + ".services.humanservice").HumanService
TargetService = importlib.import_module(P + ".services.targetservice").TargetService
LocationService = importlib.import_module(P + ".services.locationservice").LocationService
HOP = importlib.import_module(P + ".entities.objectproperties").HumanObjectProperties

MH_EYES = os.environ.get("MH_EYES", os.path.join(HERE, ".deps/makehuman/makehuman/data/eyes/high-poly/high-poly.mhclo"))

# ---------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)

# ---------------------------------------------------------------- body
macros = dict(gender=0.0, age=0.47, muscle=0.5, weight=0.45, height=0.72,  # MPFB: gender 0 = female
              proportions=0.85, cupsize=0.55, firmness=0.6,
              african=0.0, asian=0.04, caucasian=0.96)
human = HumanService.create_human()
human.name = "Elin"
for k, v in macros.items():
    HOP.set_value(k, v, entity_reference=human)
TargetService.reapply_macro_details(human)

TROOT = LocationService.get_mpfb_data("targets")
# Face/body detail targets: (folder, file stem, weight).  Mostly symmetric, plus a few
# small asymmetries so the face doesn't read as a perfectly mirrored CG average.
DETAILS = [
    ("head", "head-oval", 0.55),
    ("head", "head-invertedtriangular", 0.15),
    ("head", "head-scale-horiz-decr", 0.10),
    ("chin", "chin-width-decr", 0.35),
    ("chin", "chin-prominent-incr", 0.15),
    ("chin", "chin-height-decr", 0.10),
    ("cheek", "l-cheek-bones-incr", 0.40), ("cheek", "r-cheek-bones-incr", 0.36),
    ("cheek", "l-cheek-volume-decr", 0.20), ("cheek", "r-cheek-volume-decr", 0.22),
    ("eyes", "l-eye-scale-incr", 0.38), ("eyes", "r-eye-scale-incr", 0.35),
    ("eyes", "l-eye-corner1-up", 0.20), ("eyes", "r-eye-corner1-up", 0.22),
    ("eyes", "l-eye-height2-incr", 0.15), ("eyes", "r-eye-height2-incr", 0.12),
    ("eyes", "l-eye-bag-decr", 0.40), ("eyes", "r-eye-bag-decr", 0.40),
    ("eyes", "l-eye-eyefold-down", 0.25), ("eyes", "r-eye-eyefold-down", 0.25),
    ("eyebrows", "eyebrows-trans-down", 0.15),
    ("head", "head-scale-vert-decr", 0.15),
    ("nose", "nose-scale-horiz-decr", 0.30),
    ("nose", "nose-point-width-decr", 0.35),
    ("nose", "nose-point-up", 0.20),
    ("nose", "nose-hump-decr", 0.30),
    ("nose", "nose-scale-vert-decr", 0.10),
    ("nose", "nose-nostrils-width-decr", 0.20),
    ("mouth", "mouth-upperlip-volume-incr", 0.15),
    ("mouth", "mouth-lowerlip-volume-incr", 0.25),
    ("mouth", "mouth-cupidsbow-incr", 0.35),
    ("mouth", "mouth-scale-horiz-incr", 0.08),
    ("mouth", "mouth-angles-up", 0.30),
    ("forehead", "forehead-scale-vert-decr", 0.15),
    ("neck", "neck-scale-horiz-decr", 0.20),
    ("torso", "measure-waist-circ-decr", 0.35),
    ("hip", "hip-scale-horiz-incr", 0.15),
    ("buttocks", "buttocks-volume-incr", 0.25),
    ("legs", "measure-upperleg-height-incr", 0.15),
]
missing = []
for folder, stem, w in DETAILS:
    path = os.path.join(TROOT, folder, stem + ".target.gz")
    if not os.path.exists(path):
        missing.append(stem); continue
    TargetService.load_target(human, path, weight=w)
if missing:
    print("MISSING TARGETS:", missing)

# Eyes
eyes = HumanService.add_mhclo_asset(MH_EYES, human, asset_type="Eyes", material_type="PROCEDURAL_EYES")

# Rig for posing
try:
    rig = HumanService.add_builtin_rig(human, "default")
except Exception as e:
    rig = None; print("RIG FAILED", e)

# ---------------------------------------------------------------- helpers
from mathutils import Vector

def world_bbox(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    pts = [ev.matrix_world @ v.co for v in ev.to_mesh().vertices]
    ev.to_mesh_clear()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

elo, ehi = world_bbox(eyes)
EYE = (elo + ehi) / 2          # midpoint between the eyes
blo, bhi = world_bbox(human)
print("EYE", EYE, "BODY", blo, bhi)

if os.environ.get("INSPECT"): exec(open(os.environ["INSPECT"]).read()); sys.exit(0)
exec(open(os.path.join(HERE, "lookdev.py")).read())

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(args.out, f"elin_{args.stage}.blend"), compress=True)
print("BUILD OK", human.name, [o.name for o in bpy.data.objects])
if not args.no_render:
    render_shots()
