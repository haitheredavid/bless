# step 21: Fangs re-rooted inside the cones' inner face (x 22); min-wall pass now trims the exact shell with the opened volume + one voxel (re-meshing left voxel terraces, a sub-voxel margin cut grooves); stale inputs pruned; checks skip creased rim vertices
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

# fangs re-rooted inside the cones' inner face; min-wall pass trims the exact shell with the opened+margin volume (no voxel terraces); stale inputs pruned
c = head_geo.head_controls()
for n in ("CTL_Fang_L", "CTL_Fang_R"):  # session-made, not hand-edited
    o = bpy.data.objects[n]
    cu = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.curves.remove(cu)
c = head_geo.head_controls()
head = gn.host("Head", scene.work())
scene.link(head, scene.work())  # the solid is now a helper; the mask is the model
gn.modifier(head, head_geo.head_group(c["head"], c["cuts"]), "Head")
mask = gn.host("Mask", scene.model())
mod = gn.modifier(mask, head_geo.mask_group(head, bpy.data.objects["HeadProxy"], c["cuts"], c["teeth"]), "Mask")  # fmt: skip
materials.assign(mask, bpy.data.materials["Bone"])
head.hide_set(True)

from kit import params
params.apply(params.load(), objects=[head, mask])
t0 = time.time()
bpy.context.view_layer.update()
ev = mask.evaluated_get(bpy.context.evaluated_depsgraph_get())
bm = bmesh.new()
bm.from_mesh(ev.data)
vol = abs(bm.calc_volume())  # mm3
islands = []
seen = set()
for f in bm.faces:
    if f.index in seen:
        continue
    isl = []
    islands.append(isl)
    stack = [f]
    while stack:
        g = stack.pop()
        if g.index in seen:
            continue
        seen.add(g.index)
        isl.append(g)
        stack.extend(n for e in g.edges for n in e.link_faces if n.index not in seen)
nonman = sum(1 for e in bm.edges if not e.is_manifold)
xs = [v.co for v in bm.verts]
print({
    "s": round(time.time() - t0, 1),
    "faces": len(bm.faces),
    "islands": sorted(((len(i), [round(sum(g.calc_center_median()[k] for g in i) / len(i)) for k in range(3)]) for i in islands), reverse=True),
    "non_manifold": nonman,
    "grams_petg": round(vol / 1000 * 1.27),
    "size": [round(max(v[i] for v in xs) - min(v[i] for v in xs)) for i in range(3)],
    "inputs": gn.inputs(mod),
})
bm.free()
