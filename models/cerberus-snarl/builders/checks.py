# Requirement checks (brief.md), run by build_all.py after params are applied. Results go
# to bpy.app.driver_namespace["build_report"] for `blend build`.
#   fail: Mask one closed piece; each eye sees at least FOV_MIN (outward, down, up; rays
#         from the eyeball centres); Mask over MASK_MAX_G; more than WALL_THIN_MAX of the
#         sampled wall thicknesses under WALL_MIN; a strap slot (temple or crown) closed or
#         its bridge gone; no palate floor under the muzzle.
import math

import bmesh
import bpy
from kit import gn
from mathutils import Vector
from mathutils.bvhtree import BVHTree

EYE_Z = 420.0  # head_geo.EYE_HEIGHT
# down 30 (not cerberus-mask's 60): the sight cones carve the face; at 40 the cheeks were
# boxes beside a slot, at 30 they merge into the muzzle. The wearer tilts the head to look
# down (user calls, 2026-10-30: 60 -> 40 -> 30)
FOV_MIN = {"out": 45, "down": 30, "up": 12}  # degrees per eye
PUPIL_X, EYEBALL_Y = 31.5, 10.0  # IPD 63; eyeball centre ~10 mm behind the eye plane
# 280 g (200 -> 260 for the enclosed lower face, -> 280 for the palate floor, crown slot
# and temples; user calls 2026-10-30), PETG g/cm3
MASK_MAX_G, DENSITY = 280.0, 1.27
WALL_MIN, WALL_THIN_MAX = 1.6, 0.005  # mm; share of samples allowed under it
STRAP_X, STRAP_SPAN = 100.0, 50.0  # = head_geo: slot cutter centre |x| and length
STRAP_INNER_X = STRAP_X - STRAP_SPAN / 2  # where the temple cutters end inward
RIM_ANGLE = 0.35  # rad; a vertex whose faces turn more than this off its normal is a rim

dg = bpy.context.evaluated_depsgraph_get()
fails, report = [], {}

# the printed part: Print/Mask_Print when shown (head_geo.show("print"), left by
# bake_print()), else the live Model/Mask
baked = bpy.data.objects.get("Mask_Print")
obj = baked if baked is not None and not baked.hide_viewport else bpy.data.objects["Mask"]
report["measured"] = obj.name
ev = obj.evaluated_get(dg)
bm = bmesh.new()
bm.from_mesh(ev.data)
bm.transform(obj.matrix_world)
bm.normal_update()

# one closed piece
seen, pieces = set(), 0
for f in bm.faces:
    if f.index in seen:
        continue
    pieces += 1
    stack = [f]
    while stack:
        x = stack.pop()
        if x.index in seen:
            continue
        seen.add(x.index)
        stack += [g for e in x.edges for g in e.link_faces if g.index not in seen]
open_edges = sum(1 for e in bm.edges if not e.is_manifold)
report["pieces"], report["non_manifold"] = pieces, open_edges
if pieces != 1 or open_edges:
    fails.append(f"Mask is {pieces} pieces, {open_edges} non-manifold edges (want 1, 0)")

# weight
grams = abs(bm.calc_volume()) / 1000 * DENSITY
report["weight_g"] = round(grams)
if grams > MASK_MAX_G:
    fails.append(f"mask ~{grams:.0f} g (want <= {MASK_MAX_G:.0f})")

# wall: inward thickness from every 5th vertex. Vertices on sharp creases (cut rims) are
# skipped: their averaged normal sends the ray diagonally out through the next face, so
# they read thin where the min-wall pass already guarantees Min Wall
tree, ds, rims = BVHTree.FromBMesh(bm), [], 0
for v in list(bm.verts)[::5]:
    if max((f.normal.angle(v.normal) for f in v.link_faces), default=0.0) > RIM_ANGLE:
        rims += 1
        continue
    hit, _, _, d = tree.ray_cast(v.co - v.normal * 0.01, -v.normal, 50.0)
    if hit is not None:
        ds.append(d)
ds.sort()
thin = sum(1 for d in ds if d < WALL_MIN) / len(ds)
report["wall_mm"] = {"p0.5": round(ds[len(ds) // 200], 2), "median": round(ds[len(ds) // 2], 2),
                     "thin_share": round(thin, 4), "rim_samples_skipped": rims}  # fmt: skip
if thin > WALL_THIN_MAX:
    fails.append(f"wall: {thin:.2%} of samples under {WALL_MIN} mm (want <= {WALL_THIN_MAX:.1%})")


def _fan(origin, plane, side):
    """Degrees from straight ahead (-Y) until a ray hits the mask (within 400 mm)."""
    for a in range(120):
        ang = math.radians(side * a)
        d = (Vector((math.sin(ang), -math.cos(ang), 0)) if plane == "h"
             else Vector((0, -math.cos(ang), math.sin(ang))))  # fmt: skip
        if tree.ray_cast(origin, d, 400.0)[0] is not None:
            return a
    return 120


fov = {}
for eye, x in (("L", -PUPIL_X), ("R", PUPIL_X)):
    o = Vector((x, EYEBALL_Y, EYE_Z))
    fov[eye] = {"out": _fan(o, "h", 1 if x > 0 else -1), "down": _fan(o, "v", -1), "up": _fan(o, "v", 1)}  # fmt: skip
    for k, lo in FOV_MIN.items():
        if fov[eye][k] < lo:
            fails.append(f"FOV {eye} eye {k} {fov[eye][k]} deg (want >= {lo})")
report["fov_deg"] = fov

# strap slots: open at the centre and both end-arc centres (rays from outside to the
# cutter's inner end: in along X for the temples, down Z for the crown), with wall in the
# bridge behind each
mod = next(m for m in bpy.data.objects["Mask"].modifiers if m.type == "NODES")
sv = {k: gn.get_input(mod, f"Strap {k}") for k in ("Height", "Width", "Gap", "Bridge")}
sy = gn.get_input(mod, "Mask Back") - sv["Bridge"] - sv["Gap"] / 2
by = sy + sv["Gap"] / 2 + sv["Bridge"] / 2  # the bridge's middle
sz, reach = EYE_Z + sv["Height"], (sv["Width"] - sv["Gap"]) / 2
cz = EYE_Z + gn.get_input(mod, "Crown Height")


def _hit(o, d, length):
    return tree.ray_cast(Vector(o), Vector(d), length)[0] is not None


# per slot: the ray's start (as a function of the offset along the slot's length and its y),
# its direction and length; the slot rays must pass, the bridge ray must hit
top = cz + STRAP_SPAN / 2
slots = {
    "L": (lambda s, y: (-150, y, sz + s), (1, 0, 0), 150.0 - STRAP_INNER_X),
    "R": (lambda s, y: (150, y, sz + s), (-1, 0, 0), 150.0 - STRAP_INNER_X),
    "crown": (lambda s, y: (s, y, top), (0, 0, -1), STRAP_SPAN),
}
straps = {}
for name, (start, d, length) in slots.items():
    shut = [s for s in (-reach, 0.0, reach) if _hit(start(s, sy), d, length)]
    bridge = _hit(start(0.0, by), d, length)
    straps[name] = {"open": not shut, "bridge": bridge}
    if shut or not bridge:
        fails.append(f"strap slot {name}: closed at {shut}, bridge {'ok' if bridge else 'missing'}")  # fmt: skip
report["strap_slots"] = straps

# palate: rays up from under the Lip Line meet the muzzle floor within a wall or two
lip_z = EYE_Z + gn.get_input(mod, "Lip Line")
palate_y = gn.get_input(mod, "Palate Back")
holes = [(x, y) for x in (-15.0, 0.0, 15.0) for y in (palate_y - 15.0, -100.0)
         if not _hit((x, y, lip_z - 1.0), (0, 0, 1), 6.0)]  # fmt: skip
report["palate_holes"] = holes
if holes:
    fails.append(f"palate: no floor at (x, y) {holes}")
bm.free()

bpy.app.driver_namespace["build_report"] = {"report": report, "fails": fails, "warns": []}
print(f"checks: {report}")
if fails:
    raise AssertionError("checks failed:\n  " + "\n  ".join(fails))
