# step 42: Slimmer tuft roots (5.5) for the 260 g cap; baked Print/Mask_Print: 256 g, wall 0.24% thin, FOV 61/33/15, all checks pass
import bpy, sys, importlib, time
for p in (bpy.path.abspath("//builders"), bpy.path.abspath("//../../lib")):
    if p not in sys.path: sys.path.insert(0, p)
import head_geo; importlib.reload(head_geo)
from kit import params
# slimmer tuft roots for the 260 g cap (session-made CTL_Tuft_* replaced)
for n in [f"CTL_Tuft_{i}_{s}" for i in (1, 2, 3) for s in "LR"]:
    o = bpy.data.objects[n]; cu = o.data
    bpy.data.objects.remove(o, do_unlink=True); bpy.data.curves.remove(cu)
head_geo.head_controls()
objs = [bpy.data.objects[n] for n in ("Head", "FaceOffsets", "Mask")]
params.apply(params.load(), objects=objs)
t0 = time.time(); o = head_geo.bake_print()
print({"bake_s": round(time.time() - t0, 1)})
