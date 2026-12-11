# step 1: First build_all: data context (terrain+ortho, 573 buildings, 1676 trees), Citgo/Fenway targets, DSN_Massing_A, observers, target samples, PCD_sample
import bpy
assert bpy.data.filepath.endswith("models/fenway-viewshed/model.blend"), bpy.data.filepath
exec(open(bpy.path.abspath('//builders/build_all.py')).read(), {'__name__': 'build_all'})
dg = bpy.context.evaluated_depsgraph_get()
def ev(name):
    o = bpy.data.objects[name].evaluated_get(dg)
    g = o.evaluated_geometry() if hasattr(o, "evaluated_geometry") else None
    me = o.to_mesh()
    zs = [v.co.z for v in me.vertices]; xs=[v.co.x for v in me.vertices]
    out = {"verts": len(me.vertices), "faces": len(me.polygons)}
    if zs: out.update(x=(round(min(xs),2), round(max(xs),2)), z=(round(min(zs),2), round(max(zs),2)))
    o.to_mesh_clear()
    if g is not None and g.pointcloud: out["points"] = len(g.pointcloud.points)
    return out
summary = {c.name: len(c.objects) for c in bpy.data.collections if c.name.startswith(("VS_","BLK_","TGT_","DSN_","PTS_"))}
for n in ("DSN_Massing_A","TGT_FenwayPark","TGT_CitgoSign","OBS_Street","SMP_Targets","CTX_Trees","PCD_sample"):
    if n in bpy.data.objects: summary[n] = ev(n)
summary["CTX_Trees_verts"] = len(bpy.data.objects["CTX_Trees"].data.vertices)
print(summary)
