import bpy, sys, os
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene
os.makedirs(a[1], exist_ok=True)
s.render.filepath = os.path.join(a[1], "f_")
s.render.use_overwrite = False   # resume-safe
s.render.use_placeholder = True
bpy.ops.render.render(animation=True)
print("DONE")
