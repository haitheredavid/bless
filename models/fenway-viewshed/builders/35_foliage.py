# Foliage: CTX_Trees points from data/trees.json (data), HND_Trees from the vertices of
# Control/CTL_Hand/CTL_Hand_Trees (hand). Both through GN_FenwayViewshed_Trees.
import bpy
import vs
from kit import control, gn

if vs.wants_data() and (t := vs.data("trees.json")):
    obj = vs.mesh_object("CTX_Trees", t["xyz"], [], vs.layer("BLK_Foliage_Data"))
    vs.point_attrs(obj, {"tree_h": t["tree_h"], "crown_r": t["crown_r"]})
    gn.modifier(obj, vs.trees(), Ground=vs.ground(), Material=vs.mat("VS_Foliage"))
if vs.wants_hand():
    src = control.ensure(
        "CTL_Hand_Trees", lambda n: bpy.data.objects.new(n, bpy.data.meshes.new(n))
    )
    hand = bpy.data.collections["CTL_Hand"]
    if src.name not in hand.objects:
        for c in list(src.users_collection):
            c.objects.unlink(src)
        hand.objects.link(src)
    host = vs.follow(gn.host("HND_Trees", vs.layer("BLK_Foliage_Hand")), src)
    gn.modifier(
        host, vs.trees(), Source=src, Ground=vs.ground(), Material=vs.mat("VS_Foliage")
    )
