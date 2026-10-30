# step 16: All GN inputs into params.toml and applied (new sockets came up 0 on the existing modifier): checks pass FOV 51/120/15, 173 g, but the 64-deg down cone guts the muzzle and cheeks
import bpy
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import params, gn
objs = [bpy.data.objects["Head"], bpy.data.objects["Mask"]]
res = params.apply(params.load(), objects=objs)
print({"unused": res["unused"], "missing": params.missing(objects=objs), "mask": gn.inputs(objs[1].modifiers["Mask"])})
