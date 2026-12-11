# step 2: CTL_Observer_Path traced to Brookline Ave carriageway (OSM), Kenmore Sq to past Fenway Park; 42 observers
import bpy
assert bpy.data.filepath.endswith("models/fenway-viewshed/model.blend"), bpy.data.filepath
# Brookline Ave carriageway, Kenmore Sq -> past Fenway Park (OSM ways 1389436949, 240745678,
# 1372198529, 1430385164, 1430385165; projected to the site frame, simplified 1 m)
PATH = [(144.7, 231.7), (112.2, 215.0), (110.2, 209.4), (109.9, 187.7), (103.3, 172.4), (-102.1, -91.3)]
obj = bpy.data.objects["CTL_Observer_Path"]
cu = obj.data
cu.splines.clear()
sp = cu.splines.new("POLY")
sp.points.add(len(PATH) - 1)
for p, (x, y) in zip(sp.points, PATH):
    p.co = (x, y, 0.0, 1.0)
sp.use_cyclic_u = False
obj.location = (0, 0, 0)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
g = bpy.data.objects["OBS_Street"].evaluated_get(dg).evaluated_geometry()
zs = [v.vector.z for v in g.pointcloud.attributes["position"].data]
bpy.ops.wm.save_mainfile()
print({"observers": len(zs), "eye_z": (round(min(zs), 2), round(max(zs), 2))})
