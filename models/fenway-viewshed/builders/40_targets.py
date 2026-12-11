# Targets: Control/CTL_Target_* seeded once from data/targets.json; each empty becomes a
# sign box riding on it, each curve a massing (Height = its `height` prop).
import vs
from kit import control, gn, mesh, scene

for t in (vs.data("targets.json") or {}).get("targets", []):
    name = f"CTL_Target_{t['name']}"
    if t["kind"] == "sign":

        def sign(n, t=t):
            e = control.empty(n, t["anchor"], size=t["width"] / 2)
            for key in ("width", "height", "depth"):
                e[key] = t[key]
            return e

        control.ensure(name, sign)
    else:

        def footprint(n, t=t):
            c = control.curve(n, t["ring"])
            c["height"] = t["height"]
            return c

        control.ensure(name, footprint)
coll, m = vs.layer("TGT_Landmarks"), vs.mat("VS_Target")
for ctl in sorted(scene.control().all_objects, key=lambda o: o.name):
    if not ctl.name.startswith("CTL_Target_"):
        continue
    name = f"TGT_{ctl.name.removeprefix('CTL_Target_')}"
    if ctl.type == "EMPTY":
        w, h, d = (float(ctl.get(k, 10.0)) for k in ("width", "height", "depth"))
        box = mesh.box(name, size=(w, d, h), center=(0, 0, h / 2), coll=coll)
        box.parent = ctl
        box.matrix_parent_inverse.identity()
        box.data.materials.append(m)
    elif ctl.type == "CURVE":
        host = vs.follow(gn.host(name, coll), ctl)
        gn.modifier(
            host,
            vs.massing(),
            Footprint=ctl,
            Ground=vs.ground(),
            Height=float(ctl.get("height", 12.0)),
            Material=m,
        )
