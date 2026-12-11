# Buildings: BLD_<id> prisms from data/buildings.json (data), HND_<name> massings from
# Control/CTL_Hand/CTL_Hand_* curves with a `height` prop (hand).
from collections import defaultdict

import bpy
import vs
from kit import gn

if vs.wants_data() and (b := vs.data("buildings.json")):
    exclude = set((vs.data("targets.json") or {}).get("exclude", []))
    groups = defaultdict(list)
    for p in b["parts"]:
        if p["bld"] not in exclude:
            groups[p["bld"]].append(p)
    coll, m = vs.layer("BLK_Buildings_Data"), vs.mat("VS_Building")
    for bld, parts in groups.items():
        verts, faces = [], []
        for p in parts:
            n = len(verts)
            verts += p["v"]
            faces += [[i + n for i in f] for f in p["f"]]
        obj = vs.mesh_object(f"BLD_{bld}", verts, faces, coll)
        obj.data.materials.append(m)
        first = parts[0]
        for key in ("name", "address", "use"):
            if first.get(key):
                obj[key] = first[key]
        obj["ground"] = first["ground"]
        obj["top"] = max(p["top"] for p in parts)
if vs.wants_hand():
    hand = bpy.data.collections.get("CTL_Hand")
    curves = [o for o in (hand.all_objects if hand else []) if o.type == "CURVE"]
    for c in sorted(curves, key=lambda o: o.name):
        if not c.name.startswith("CTL_Hand_"):
            continue
        host = gn.host(
            f"HND_{c.name.removeprefix('CTL_Hand_')}", vs.layer("BLK_Buildings_Hand")
        )
        vs.follow(host, c)
        gn.modifier(
            host,
            vs.massing(),
            Footprint=c,
            Ground=vs.ground(),
            Height=float(c.get("height", 12.0)),
            Material=vs.mat("VS_Building"),
        )
