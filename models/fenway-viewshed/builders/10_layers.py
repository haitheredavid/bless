# Layers: VS_* collections under Model, VS_* materials, and Control/CTL_Hand for traced blocks.
import bpy
import vs
from kit import scene

for name in vs.LAYERS:
    vs.layer(name)
for name in vs.COLOURS:
    vs.mat(name)
tags = [
    e.identifier
    for e in bpy.types.Collection.bl_rna.properties["color_tag"].enum_items
    if e.identifier != "NONE"
]
for coll, i in (("VS_Targets", 0), ("VS_Designs", 4), ("VS_Points", 2)):
    bpy.data.collections[coll].color_tag = tags[i]
scene.collection("CTL_Hand", scene.control())
