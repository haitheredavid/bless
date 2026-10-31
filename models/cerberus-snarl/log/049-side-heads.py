# step 49: Pauldron version (user: heads sitting on the shoulders like armour): GN_Snarl_SideHead gains Pauldron (switches the pose to CTL_PauldronPose_L/R, drops neck and clip plate) and carves HeadProxy grown by Shoulder Clear 3 out of the underside; [variants.pauldron] Pauldron + Side Scale 0.65. Heads sunk over the shoulder caps facing outward: left nose up (yaw 85, pitch -20), right nose down/forward (yaw -65, pitch 15). L 187x134x107 761 cm3, R 175x125x158 889 cm3, manifold
import time

import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import gn, params

t0 = time.time()
p = "/Users/david/projects/bless/models/cerberus-snarl/builders/30_side.py"
exec(compile(open(p).read(), p, "exec"), {"__file__": p, "__name__": "__main__"})
objs = [bpy.data.objects["SideHead_L"], bpy.data.objects["SideHead_R"]]
params.apply("base", objects=objs)
for o in objs:  # try the pauldron version live (params [variants.pauldron])
    gn.set_input(o.modifiers["SideHead"], "Pauldron", True)
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for o in objs:
    e = o.evaluated_get(dg)
    out[o.name] = ([round(v) for v in e.dimensions], len(e.data.polygons))
print(out, "t", round(time.time() - t0, 1))
import math

import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import gn

# Sink the heads over the shoulder caps (the carve turns them into armour shells), bigger,
# faces turned outward: left rears (nose up), right lunges (nose down and forward).
POSES = {"L": ((200.0, 50.0, 245.0), (-20.0, 0.0, 85.0)), "R": ((-195.0, 20.0, 230.0), (15.0, 0.0, -65.0))}
SCALE = 0.65
dg = None
out = {}
for s, (loc, rot) in POSES.items():
    e = bpy.data.objects[f"CTL_PauldronPose_{s}"]
    e.location = loc
    e.rotation_euler = [math.radians(a) for a in rot]
    gn.set_input(bpy.data.objects[f"SideHead_{s}"].modifiers["SideHead"], "Side Scale", SCALE)
dg = bpy.context.evaluated_depsgraph_get()
for s in "LR":
    o = bpy.data.objects[f"SideHead_{s}"].evaluated_get(dg)
    out[s] = [round(v) for v in o.dimensions]
print(out)
import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import gn

# Sink the pauldron heads ~40 mm so the cranium wraps the shoulder cap; 3 mm clearance
# for padding (the new input had come in at 0).
Z = {"L": 205.0, "R": 195.0}
for s, z in Z.items():
    bpy.data.objects[f"CTL_PauldronPose_{s}"].location.z = z
    gn.set_input(bpy.data.objects[f"SideHead_{s}"].modifiers["SideHead"], "Shoulder Clear", 3.0)
dg = bpy.context.evaluated_depsgraph_get()
print({s: [round(v) for v in bpy.data.objects[f"SideHead_{s}"].evaluated_get(dg).dimensions] for s in "LR"})

# then: kit.params.apply("pauldron", objects=[SideHead_L, SideHead_R])  (Shoulder Voxel Size had come in at 0: no carve)
