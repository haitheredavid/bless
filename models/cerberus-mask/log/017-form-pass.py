# step 17: Deeper sockets: inner orbit rim down the nose side, carved into a funnel by the vision cones (no FOV loss: 114/65 out, 86 down, 14 up); Visor Black object-linked material so the sockets read dark; mask 176 g
# step 17: deeper sockets - inner orbit rim carved into a funnel by the vision cones,
# black visor material (builders/blob_geo.py HEAD["CenterOrbits"], 20_heads.py)
import importlib
import sys

import bpy

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
sys.path.insert(0, bpy.path.abspath("//builders"))
import blob_geo
from kit import materials

importlib.reload(blob_geo)
blob_geo.head_controls()
visor = materials.assign(
    bpy.data.objects["Visor"],
    materials.principled("Visor Black", "#141414", roughness=0.6),
)
visor.material_slots[0].link = "OBJECT"  # GN output's [None] list hides a data material
visor.material_slots[0].material = bpy.data.materials["Visor Black"]
print(sorted(o.name for o in bpy.data.collections["CTL_Head_CenterOrbits"].objects))
