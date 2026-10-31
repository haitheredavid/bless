# step 18: Cupped ears: front/back rims + thin web recessed inward-back (opens forward like a dog's), base widened, back rim clear of Mask Back (no clip slivers); Ear Size 0.8; blob_geo stamps hashed as floats (int defaults made every curve look hand-edited, so changed defaults never applied); mask 132 g, FOV R 69
# step 18: cupped ears - front/back rims + recessed web, clear of Mask Back; Ear Size 0.8
# (builders/blob_geo.py HEAD["Ears"]; params.toml "Ear Size")
import importlib
import sys

import bpy

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
sys.path.insert(0, bpy.path.abspath("//builders"))
import blob_geo
from kit import gn

importlib.reload(blob_geo)
blob_geo.head_controls()
gn.set_input(next(m for m in bpy.data.objects["Rig"].modifiers if m.type == "NODES"), "Ear Size", 0.8)
