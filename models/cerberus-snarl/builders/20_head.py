# The head and the mask (head_geo.py has the parts, node groups and display modes).
#   Control/CTL_Head, CTL_Cuts, CTL_Teeth, CTL_Mane, CTL_Parked  blob curves, created if missing
#   Work/Head         GN_Snarl_Head: blended head minus cutters and the sight cones
#   Work/FaceOffsets  GN_Snarl_FaceOffsets: HeadProxy grown by Face Clear (+ Wall); its own
#                     object so Blender caches it across mask and head edits
#   Model/Mask        GN_Snarl_Mask: the wearable shell + teeth + mane, min-wall trimmed
# build_all applies params.toml afterwards; 90_print.py bakes the result into Print.
import importlib
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import head_geo
from kit import gn, materials, scene

importlib.reload(head_geo)

c = head_geo.head_controls()
head = gn.host("Head", scene.work())
gn.modifier(head, head_geo.head_group(c["head"], c["cuts"]), "Head")
faces = gn.host("FaceOffsets", scene.work())
gn.modifier(faces, head_geo.face_group(bpy.data.objects["HeadProxy"]), "FaceOffsets")
faces.hide_viewport = True  # the mask's input only
mask = gn.host("Mask", scene.model())
gn.modifier(mask, head_geo.mask_group(head, faces, c["cuts"], c["teeth"], c["mane"]), "Mask")  # fmt: skip
bone = bpy.data.materials.get("Bone") or materials.principled("Bone", "#d9d3c7")
for obj in (head, mask):
    materials.assign(obj, bone)
head_geo.show("mask")
