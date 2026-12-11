# step 3: Rebuild with 1 cm-snapped building prisms (no degenerate caps) and reseed CTL_Target_FenwayPark from a sliver-closed ring (was pinched, non-manifold)
import bpy, bmesh
assert bpy.data.filepath.endswith("models/fenway-viewshed/model.blend"), bpy.data.filepath
# CTL_Target_FenwayPark was seeded from a pinched (invalid) ring; drop it so 40_targets reseeds it
old = bpy.data.objects.get("CTL_Target_FenwayPark")
if old is not None:
    bpy.data.objects.remove(old, do_unlink=True)
exec(open(bpy.path.abspath('//builders/build_all.py')).read(), {'__name__': 'build_all'})
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for n in ("TGT_FenwayPark", "DSN_Massing_A"):
    o = bpy.data.objects[n].evaluated_get(dg); me = o.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me)
    zs = [v.co.z for v in bm.verts]
    out[n] = {"non_manifold": sum(not e.is_manifold for e in bm.edges), "z_span": round(max(zs) - min(zs), 2)}
    bm.free(); o.to_mesh_clear()
out["BLD"] = len(bpy.data.collections["BLK_Buildings_Data"].objects)
print(out)
