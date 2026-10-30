# step 40: Speed: face offsets on their own cached Work/FaceOffsets object (preview mask step 3.0 -> 1.15 s); head_geo.show(head|mask|print) display modes (head mode 1.1 s); bake_print() freezes Mask into Print/Mask_Print; checks measure the bake in print mode; blend views --collection Print renders it headless (5 views 17 s, was OOM-killed)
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

# speed: face offsets on their own cached object; show()/bake_print() display modes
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
