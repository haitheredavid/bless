# step 50: Side heads as head-only prints <= 2 h: Head Only mode (no neck/plate, back of skull cut flat at Mount Back), Side Scale 0.35, baked to Side_L/Side_R packs
import bpy, sys, importlib, bmesh
assert bpy.data.filepath.endswith('models/cerberus-snarl/model.blend'), bpy.data.filepath
for n in ("tmp_probe", "tmp_pose"):
    if (o := bpy.data.objects.get(n)) is not None:
        bpy.data.objects.remove(o)
B = '/Users/david/projects/bless/models/cerberus-snarl/builders'
if B not in sys.path: sys.path.insert(0, B)
from kit import params, mesh
importlib.reload(params); importlib.reload(mesh)
p = B + "/30_side.py"
exec(compile(open(p).read(), p, "exec"), {"__file__": p, "__name__": "30_side"})
import head_geo, side_geo
importlib.reload(head_geo); importlib.reload(side_geo)
objs = [bpy.data.objects["SideHead_L"], bpy.data.objects["SideHead_R"]]
params.apply(params.load("base"), objects=objs)
print("missing", params.missing("base"))
sides = side_geo.bake_sides()
head_geo.show("print")
for s, o in sides.items():
    bm = bmesh.new(); bm.from_mesh(o.data)
    print(s, tuple(round(v) for v in o.dimensions), round(bm.calc_volume() / 1000, 1), "cm3", len(o.data.polygons))
    bm.free()
