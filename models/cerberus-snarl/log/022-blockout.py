# step 22: Jaw Line -25: 194 g; all checks pass (1 piece, wall p0.5 1.65 / 0.39% thin, FOV 51/46/15)
import bpy
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import params, gn
objs = [bpy.data.objects["Head"], bpy.data.objects["Mask"]]
res = params.apply(params.load(), objects=objs)
print({"unused": res["unused"], "missing": params.missing(objects=objs), "mask": gn.inputs(objs[1].modifiers["Mask"])})
