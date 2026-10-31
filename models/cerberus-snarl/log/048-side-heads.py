# step 48: Side Scale 0.6 -> 0.5 for print time; swan-arched necks (r 26 at the plate -> 19 -> 21 into the skull underside); left rears (pitch -20, yaw +30, pupils z 385), right lunges (pitch +12, yaw -30, pupils z 335, forward). Parts 116x166x223 / 108x214x184 mm, 672 cm3 solid, 744 cm2 surface, manifold
import math

import bpy
from mathutils import Euler, Matrix, Vector

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import gn

SCALE = 0.5
# pose: pupil midpoint, XYZ Euler deg; neck: swan arch from the plate (x, y, z, radius),
# ending at the posed skull underside (head frame (0, 60, -20) full scale)
POSES = {
    "L": ((205.0, 40.0, 385.0), (-20.0, 0.0, 30.0),
          [(150.0, 85.0, 240.0, 26.0), (162.0, 105.0, 290.0, 21.0), (185.0, 85.0, 335.0, 19.0)]),
    "R": ((-205.0, -15.0, 335.0), (12.0, 0.0, -30.0),
          [(-150.0, 85.0, 240.0, 26.0), (-168.0, 95.0, 280.0, 21.0), (-192.0, 55.0, 305.0, 19.0)]),
}
END = Vector((0.0, 60.0, -20.0))
out = {}
for s, (loc, rot, pts) in POSES.items():
    pose = bpy.data.objects[f"CTL_SidePose_{s}"]
    pose.location = loc
    pose.rotation_euler = Euler([math.radians(a) for a in rot])
    m = Matrix.Translation(loc) @ pose.rotation_euler.to_matrix().to_4x4()
    end = m @ (END * SCALE)
    pts = pts + [(*end, 21.0)]
    neck = bpy.data.objects[f"CTL_Neck_{s}"]
    sp = neck.data.splines[0]
    if len(sp.bezier_points) < len(pts):
        sp.bezier_points.add(len(pts) - len(sp.bezier_points))
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p[:3]
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = p[3]
    mod = bpy.data.objects[f"SideHead_{s}"].modifiers["SideHead"]
    gn.set_input(mod, "Side Scale", SCALE)
    out[s] = [round(v) for v in end]
dg = bpy.context.evaluated_depsgraph_get()
for s in "LR":
    e = bpy.data.objects[f"SideHead_{s}"].evaluated_get(dg)
    lo = [round(min(c[i] for c in e.bound_box)) for i in range(3)]
    hi = [round(max(c[i] for c in e.bound_box)) for i in range(3)]
    out[s + "_bounds"] = (lo, hi)
print(out)
