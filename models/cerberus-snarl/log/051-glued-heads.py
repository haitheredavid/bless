# step 51: Side heads glued to the mask: Mount Pose on the side lobes, Work/Head + Mask_Print carved from the back (saddle), print-frame bake; placed under the temple slot and clear of the outward sight
import bpy, sys, importlib, bmesh, time
assert bpy.data.filepath.endswith('models/cerberus-snarl/model.blend'), bpy.data.filepath
B = '/Users/david/projects/bless/models/cerberus-snarl/builders'
if B not in sys.path: sys.path.insert(0, B)
from kit import params, mesh
importlib.reload(params); importlib.reload(mesh)
t0 = time.time()
p = B + "/30_side.py"
exec(compile(open(p).read(), p, "exec"), {"__file__": p, "__name__": "30_side"})
import head_geo, side_geo, math
importlib.reload(head_geo); importlib.reload(side_geo)
for k, d in side_geo.SIDES.items():  # move the mount empties to the new defaults
    e = bpy.data.objects[f"CTL_MountPose_{k}"]
    e.location = d["mount"][0]; e.rotation_euler = [math.radians(a) for a in d["mount"][1]]
objs = [bpy.data.objects["SideHead_L"], bpy.data.objects["SideHead_R"]]
params.apply(params.load("base"), objects=objs)
print("missing", params.missing("base"))
sides = side_geo.bake_sides()
head_geo.show("print")
for s, o in sides.items():
    bm = bmesh.new(); bm.from_mesh(o.data)
    lo = [round(min(v.co[i] for v in o.data.vertices)) for i in range(3)]
    hi = [round(max(v.co[i] for v in o.data.vertices)) for i in range(3)]
    print(s, lo, hi, round(bm.calc_volume() / 1000, 1), "cm3", len(o.data.polygons))
    bm.free()
print(f"{time.time() - t0:.1f}s")
