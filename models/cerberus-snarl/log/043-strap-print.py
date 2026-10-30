# step 43: Temple strap slots: 25 x 4 mm stadium a side in the upper lobe (pupils +60, 8 mm bridge to Mask Back), cut in the shell difference before the mane; the eye-level band is open (sight path) and the cheek lobe sits over the ear
import bpy, sys, time, importlib
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
ROOT = "/Users/david/projects/bless"
for p in (f"{ROOT}/lib", f"{ROOT}/models/cerberus-snarl/builders"):
    if p not in sys.path:
        sys.path.insert(0, p)
import kit.gn, kit.params
importlib.reload(kit.gn)
import head_geo
importlib.reload(head_geo)
from kit import params

C = {n: bpy.data.collections[n] for n in ("CTL_Cuts", "CTL_Teeth", "CTL_Mane")}
head_geo.mask_group(bpy.data.objects["Head"], bpy.data.objects["FaceOffsets"], C["CTL_Cuts"], C["CTL_Teeth"], C["CTL_Mane"])
params.apply("base")
head_geo.show("mask")
t0 = time.time()
dg = bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
ev = bpy.data.objects["Mask"].evaluated_get(dg)
print({"faces": len(ev.data.polygons), "eval_s": round(time.time() - t0, 1),
       "dims": tuple(round(d, 1) for d in ev.dimensions)})
