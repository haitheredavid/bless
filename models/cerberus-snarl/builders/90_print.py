# Bake the evaluated mask into Print/Mask_Print: the print part, and what export, render,
# views and checks.py read ([export]/[render] collection = "Print"). The params are applied
# here first because build_all applies them only after the builders; it re-applies the same
# values afterwards. Leaves the viewport in head_geo's `print` mode (live mask off), so the
# saved file opens without evaluating the ~10 s mask.
import importlib
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import head_geo
from kit import params

importlib.reload(head_geo)

variant = bpy.app.driver_namespace.get("build_variant", "base")
objs = [bpy.data.objects[n] for n in ("Head", "FaceOffsets", "Mask")]
params.apply(params.load(variant), objects=objs)
baked = head_geo.bake_print()
print(f"90_print: baked {baked.name} ({len(baked.data.polygons)} faces, {variant})")
