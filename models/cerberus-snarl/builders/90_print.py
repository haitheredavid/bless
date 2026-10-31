# Bake the evaluated parts: the mask into Print/Mask_Print (what export, render, views and
# checks.py read: [export]/[render] collection = "Print"), then each side head into
# Side_<s>/SideHead_<s>_Print (its own pack: `blend print-pack <m> --collection Side_L`).
# The mask goes first: the head-only side heads carve Mask_Print out of their glue face.
# The params are applied here first because build_all applies them only after the
# builders; it re-applies the same values afterwards. Leaves the viewport in head_geo's
# `print` mode (live mask off), so the saved file opens without evaluating the ~10 s mask.
import importlib
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import head_geo
import side_geo
from kit import params

importlib.reload(head_geo)
importlib.reload(side_geo)

variant = bpy.app.driver_namespace.get("build_variant", "base")
names = ("Head", "FaceOffsets", "Mask", "SideHead_L", "SideHead_R")
params.apply(params.load(variant), objects=[bpy.data.objects[n] for n in names])
baked = head_geo.bake_print()
print(f"90_print: baked {baked.name} ({len(baked.data.polygons)} faces, {variant})")
sides = side_geo.bake_sides()
head_geo.show("print")
for obj in sides.values():
    print(f"90_print: baked {obj.name} ({len(obj.data.polygons)} faces)")
