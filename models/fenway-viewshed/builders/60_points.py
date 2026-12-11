# Point sets: observers along Control/CTL_Observer_Path, samples on VS_Targets surfaces,
# and one PCD_<name> per data/points/<name>.json (`blend context points`).
import json

import bpy
import vs
from kit import control, gn

path = control.ensure(
    "CTL_Observer_Path",
    lambda n: control.curve(n, [(-300, -150), (0, -150), (300, -150)], closed=False),
)
m = vs.mat("VS_Points")
obs = vs.follow(gn.host("OBS_Street", vs.layer("PTS_Observers")), path)
gn.modifier(obs, vs.observers(), Path=path, Ground=vs.ground(), Material=m)
smp = gn.host("SMP_Targets", vs.layer("PTS_TargetSamples"))
gn.modifier(
    smp, vs.target_samples(), Targets=bpy.data.collections["VS_Targets"], Material=m
)
for f in sorted((vs.DATA / "points").glob("*.json")):
    p = json.loads(f.read_text())
    obj = vs.mesh_object(f"PCD_{p['name']}", p["xyz"], [], vs.layer("PTS_Custom"))
    vs.point_attrs(obj, p.get("attrs", {}))
    gn.modifier(obj, vs.point_display(), Material=m)
