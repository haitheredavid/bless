# step 24: Muzzle Start -60: the Jaw Line cut also takes the flat bar the cones left beside the muzzle root (flews/jaw remnants); 173 g, all checks pass, nothing blocks down/out
import bpy
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import params, gn
objs = [bpy.data.objects["Head"], bpy.data.objects["Mask"]]
res = params.apply(params.load(), objects=objs)
print({"unused": res["unused"], "missing": params.missing(objects=objs), "mask": gn.inputs(objs[1].modifiers["Mask"])})
