# step 4: TargetSamples reads VS_Targets in ORIGINAL space: RELATIVE crashed Blender 5.2 headless views (SIGBUS in Distribute on re-eval)
import bpy
assert bpy.data.filepath.endswith("models/fenway-viewshed/model.blend"), bpy.data.filepath
# GN_FenwayViewshed_TargetSamples now reads VS_Targets in ORIGINAL space (RELATIVE crashed headless views)
exec(open(bpy.path.abspath('//builders/build_all.py')).read(), {'__name__': 'build_all'})
t = bpy.data.node_groups["GN_FenwayViewshed_TargetSamples"]
ci = next(n for n in t.nodes if n.bl_idname == "GeometryNodeCollectionInfo")
dg = bpy.context.evaluated_depsgraph_get()
ev = bpy.data.objects["SMP_Targets"].evaluated_get(dg); g = ev.evaluated_geometry()
print({"space": ci.transform_space, "samples": len(g.pointcloud.attributes["position"].data)})
