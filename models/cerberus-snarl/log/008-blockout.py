# step 8: Compact pass: muzzle reach -30 mm, smaller dome, lower/tighter horns with 3.2 mm tips, ears tucked, twin flat-topped Muzzle blobs replace the single Bridge (CTL_Bridge removed); 232x314x302 -> 220x268x261
import importlib
import sys
import time

import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
HERE = bpy.path.abspath("//builders")
LIB = bpy.path.abspath("//../../lib")
for p in (HERE, LIB):
    if p not in sys.path:
        sys.path.insert(0, p)
import head_geo
from kit import gn, materials, scene

importlib.reload(head_geo)

old = bpy.data.objects.get("CTL_Bridge")  # replaced by the twin CTL_Muzzle_L/R
if old is not None:
    cu = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.curves.remove(cu)
head_c, cuts_c = head_geo.head_controls(replace=True)  # session-made defaults, not hand-edited
head = gn.host("Head", scene.model())
mod = gn.modifier(head, head_geo.head_group(head_c, cuts_c), "Head")
mat = bpy.data.materials.get("Bone") or materials.principled("Bone", "#d9d3c7")
materials.assign(head, mat)
t0 = time.time()
bpy.context.view_layer.update()
ev = head.evaluated_get(bpy.context.evaluated_depsgraph_get())
m = ev.data
xs = [v.co for v in m.vertices]
print({
    "curves": len(head_c.objects), "cuts": len(cuts_c.objects), "inputs": gn.inputs(mod),
    "faces": len(m.polygons),
    "eval_s": round(time.time() - t0, 1),
    "min": [round(min(v[i] for v in xs)) for i in range(3)],
    "max": [round(max(v[i] for v in xs)) for i in range(3)],
})
