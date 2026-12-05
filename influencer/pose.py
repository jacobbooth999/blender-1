# Relaxed standing pose (executed in build.py globals). Head stays neutral here; the hair is
# groomed against this pose and then parented to the head bone, so head turns come later.
from mathutils import Matrix, Quaternion

def aim(bone_name, world_dir):
    pb = rig.pose.bones[bone_name]
    bpy.context.view_layer.update()
    cur = (pb.tail - pb.head).normalized()
    q = cur.rotation_difference(Vector(world_dir).normalized())
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()

def twist(bone_name, axis, deg):
    pb = rig.pose.bones[bone_name]
    pb.rotation_mode = "XYZ"
    r = list(pb.rotation_euler); r["XYZ".index(axis)] += math.radians(deg); pb.rotation_euler = r
    bpy.context.view_layer.update()

def apply_pose():
    for side, sx in (("L", 1), ("R", -1)):
        aim(f"upperarm01.{side}", (sx * 0.20, 0.06, -1.0))
        aim(f"upperarm02.{side}", (sx * 0.20, 0.06, -1.0))
        aim(f"lowerarm01.{side}", (sx * 0.12, -0.20 if side == "L" else -0.10, -1.0))
        aim(f"lowerarm02.{side}", (sx * 0.12, -0.20 if side == "L" else -0.10, -1.0))
        aim(f"wrist.{side}", (sx * 0.05, -0.12, -1.0))
    # gentle contrapposto: weight on her right leg
    aim("upperleg01.L", (0.06, -0.04, -1.0))
    aim("upperleg02.L", (0.06, -0.04, -1.0))
    aim("lowerleg01.L", (0.02, 0.05, -1.0))
    # soften fingers a little
    for side in ("L", "R"):
        for f in range(2, 6):
            for j in (1, 2, 3):
                try:
                    twist(f"finger{f}-{j}.{side}", "X", 12 + 4 * j)
                except KeyError:
                    pass

apply_pose()
