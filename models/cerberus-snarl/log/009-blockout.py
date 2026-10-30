# step 9: Wearable shell: Head moved to Work; Model/Mask = GN_Snarl_Mask (wall offset, HeadProxy + Face Clear, Mask Back, muzzle cavity dropped by Mouth Drop so the mouth is free, eye cutters again); fangs to CTL_Teeth, unioned after shelling. Fixed _bool: INTERSECT/UNION read only Mesh 2
import importlib
import sys
import time

import bmesh
import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
for p in (bpy.path.abspath("//builders"), bpy.path.abspath("//../../lib")):
    if p not in sys.path:
        sys.path.insert(0, p)
import head_geo
from kit import gn, materials, scene

importlib.reload(head_geo)

# fangs moved CTL_Head -> CTL_Teeth (session-made defaults, not hand-edited)
c = head_geo.head_controls(replace=True)
head = gn.host("Head", scene.work())
scene.link(head, scene.work())  # the solid is now a helper; the mask is the model
gn.modifier(head, head_geo.head_group(c["head"], c["cuts"]), "Head")
mask = gn.host("Mask", scene.model())
mod = gn.modifier(mask, head_geo.mask_group(head, bpy.data.objects["HeadProxy"], c["cuts"], c["teeth"]), "Mask")  # fmt: skip
materials.assign(mask, bpy.data.materials["Bone"])
head.hide_set(True)

t0 = time.time()
bpy.context.view_layer.update()
ev = mask.evaluated_get(bpy.context.evaluated_depsgraph_get())
bm = bmesh.new()
bm.from_mesh(ev.data)
vol = abs(bm.calc_volume())  # mm3
islands = 0
seen = set()
for f in bm.faces:
    if f.index in seen:
        continue
    islands += 1
    stack = [f]
    while stack:
        g = stack.pop()
        if g.index in seen:
            continue
        seen.add(g.index)
        stack.extend(n for e in g.edges for n in e.link_faces if n.index not in seen)
nonman = sum(1 for e in bm.edges if not e.is_manifold)
xs = [v.co for v in bm.verts]
print({
    "s": round(time.time() - t0, 1),
    "faces": len(bm.faces),
    "islands": islands,
    "non_manifold": nonman,
    "grams_petg": round(vol / 1000 * 1.27),
    "size": [round(max(v[i] for v in xs) - min(v[i] for v in xs)) for i in range(3)],
    "inputs": gn.inputs(mod),
})
bm.free()
