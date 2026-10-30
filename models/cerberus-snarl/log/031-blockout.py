# step 31: Min Wall (trim pass) 1.2: at 1.6 the 0.4 mm shrunk core was under the 0.5 mm voxel and broke into holes; checks still enforce 1.6 measured. 187 g, all checks pass
import bpy
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import params, gn
objs = [bpy.data.objects["Head"], bpy.data.objects["Mask"]]
res = params.apply(params.load(), objects=objs)
print({"unused": res["unused"], "missing": params.missing(objects=objs), "mask": gn.inputs(objs[1].modifiers["Mask"])})
