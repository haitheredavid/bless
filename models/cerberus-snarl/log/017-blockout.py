# step 17: Relaxed down sight to >= 40 (user call; 60 guts the snout): Vision Down 46 / In 4; checks.py FOV down 40
import bpy
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import params, gn
objs = [bpy.data.objects["Head"], bpy.data.objects["Mask"]]
res = params.apply(params.load(), objects=objs)
print({"unused": res["unused"], "missing": params.missing(objects=objs), "mask": gn.inputs(objs[1].modifiers["Mask"])})
