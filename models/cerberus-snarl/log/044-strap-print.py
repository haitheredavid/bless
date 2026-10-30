# step 44: Palate floor (user: bottom fully open, teeth hanging off a 2 mm rim): forward of Palate Back -45 the hollow stops a Wall above Lip Line, so the muzzle and cheeks keep a floor the fangs root in, mouth open behind; crown strap slot (user) through the dome top on the midline, temple slots kept. 271 g (over 260)
import bpy, sys, time, importlib
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
ROOT = "/Users/david/projects/bless"
for p in (f"{ROOT}/lib", f"{ROOT}/models/cerberus-snarl/builders"):
    if p not in sys.path:
        sys.path.insert(0, p)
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
import bmesh
bm = bmesh.new(); bm.from_mesh(ev.data)
print({"faces": len(ev.data.polygons), "eval_s": round(time.time() - t0, 1),
       "grams": round(abs(bm.calc_volume()) / 1000 * 1.27),
       "dims": tuple(round(d, 1) for d in ev.dimensions)})
bm.free()
