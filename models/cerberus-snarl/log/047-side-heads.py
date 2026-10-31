# step 47: Side heads: GN_Snarl_SideHead (builders/side_geo.py) poses the centre head's CTL_Head/Mane/Teeth/Cuts blobs (no sight cones, no shell: a solid the slicer fills sparsely) by CTL_SidePose_L/R, blends a CTL_Neck_L/R blob neck in, and adds a 60x100x5 clip plate with two 25x4 strap slots; Model/SideHead_L/R sit on the shoulders, local z=0 = plate underside = print bed
import importlib
import sys
import time

import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
B = "/Users/david/projects/bless/models/cerberus-snarl/builders"
if B not in sys.path:
    sys.path.insert(0, B)
import head_geo
import side_geo
from kit import materials

importlib.reload(head_geo)
importlib.reload(side_geo)

t0 = time.time()
c = side_geo.side_controls()
hosts = side_geo.side_hosts(c)
bone = bpy.data.materials.get("Bone") or materials.principled("Bone", "#d9d3c7")
for o in hosts.values():
    materials.assign(o, bone)
dg = bpy.context.evaluated_depsgraph_get()
out = {}
for s, o in hosts.items():
    e = o.evaluated_get(dg)
    me = e.data
    out[s] = {"dims": [round(v, 1) for v in e.dimensions], "verts": len(me.vertices)}
print(out, "t", round(time.time() - t0, 1))
