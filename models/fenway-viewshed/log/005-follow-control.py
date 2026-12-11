# step 5: GN hosts parented to their Control object; Control inputs ORIGINAL, Ground RELATIVE, so studio views keep massings on-model
import bpy
assert bpy.data.filepath.endswith("models/fenway-viewshed/model.blend"), bpy.data.filepath
# Control inputs read in ORIGINAL space, hosts parented to their Control object (vs.follow);
# Ground stays RELATIVE. Keeps results on-model when `blend views` re-places it.
exec(open(bpy.path.abspath('//builders/build_all.py')).read(), {'__name__': 'build_all'})
dg = bpy.context.evaluated_depsgraph_get()
def wb(n):
    o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh()
    ws = [o.matrix_world @ v.co for v in me.vertices]; e.to_mesh_clear()
    return (round(min(v.x for v in ws), 2), round(max(v.x for v in ws), 2), round(min(v.z for v in ws), 2), round(max(v.z for v in ws) - min(v.z for v in ws), 2))
def pc(n):
    o = bpy.data.objects[n]; e = o.evaluated_get(dg); g = e.evaluated_geometry()
    P = [o.matrix_world @ v.vector for v in g.pointcloud.attributes["position"].data]
    return len(P), tuple(round(c, 1) for c in P[0])
print({"DSN": wb("DSN_Massing_A"), "FENWAY": wb("TGT_FenwayPark"), "OBS": pc("OBS_Street"), "SMP": pc("SMP_Targets")[0],
       "parents": {n: bpy.data.objects[n].parent.name for n in ("DSN_Massing_A", "TGT_FenwayPark", "OBS_Street")}})
