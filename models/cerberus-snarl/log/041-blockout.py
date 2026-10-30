# step 41: Elliptical sight cones (apex + 32-point quarter-ellipse rim through the Out/In/Up/Down angles): curved carved faces, cheeks read as rounded jowls instead of boxes; axis angles unchanged (down measures 33)
import importlib
import sys
import time

import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
for p in (bpy.path.abspath("//builders"), bpy.path.abspath("//../../lib")):
    if p not in sys.path:
        sys.path.insert(0, p)
import head_geo
from kit import gn, params, scene

importlib.reload(head_geo)

# elliptical sight cones (curved carved faces, fuller cheek diagonals) in GN_Snarl_Head and the mask liner
c = head_geo.head_controls()
head = gn.host("Head", scene.work())
gn.modifier(head, head_geo.head_group(c["head"], c["cuts"]), "Head")
faces = gn.host("FaceOffsets", scene.work())
gn.modifier(faces, head_geo.face_group(bpy.data.objects["HeadProxy"]), "FaceOffsets")
faces.hide_render = True
mask = gn.host("Mask", scene.model())
gn.modifier(mask, head_geo.mask_group(head, faces, c["cuts"], c["teeth"], c["mane"]), "Mask")  # fmt: skip
objs = [head, faces, mask]
res = params.apply(params.load("preview"), objects=objs)
head_geo.show("mask")
faces.hide_viewport = True  # a helper: evaluated as the mask's input, never shown

dg = bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()
mask.evaluated_get(dg)
gn.set_input(mask.modifiers["Mask"], "Jaw Line", -67.0)  # a mask-only edit, timed
t0 = time.time()
bpy.context.view_layer.update()
mask.evaluated_get(dg)
t_mask = round(time.time() - t0, 2)
gn.set_input(mask.modifiers["Mask"], "Jaw Line", -68.0)
bpy.context.view_layer.update()
print({"unused": res["unused"], "missing": params.missing("preview", objects=objs),
       "preview_mask_step_s": t_mask, "faces": len(faces.evaluated_get(dg).data.vertices)})  # fmt: skip
