# Requirement checks (brief.md), run by build_all.py after params are applied. Results go
# to bpy.app.driver_namespace["build_report"] for `blend build`.
#   fail: Mask one closed piece; each eye sees at least FOV_MIN (outward, down, up; rays
#         from the eyeball centres); Mask over MASK_MAX_G; more than WALL_THIN_MAX of the
#         sampled wall thicknesses under WALL_MIN; a strap slot (temple or crown) closed or
#         its bridge gone; no palate floor under the muzzle; a baked side head not one
#         closed piece, or (Head Only) its glue saddle under GLUE_MIN_MM2 on the mask or
#         within SLOT_MARGIN of the temple slot, or the head cutting the outward sight.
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


def _pieces(bm) -> int:
    seen, n = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        n += 1
        stack = [f]
        while stack:
            x = stack.pop()
            if x.index in seen:
                continue
            seen.add(x.index)
            stack += [g for e in x.edges for g in e.link_faces if g.index not in seen]
    return n


# one closed piece
pieces = _pieces(bm)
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

# side heads (Side_<s>/SideHead_<s>_Print, side_geo.bake_sides): each its own print.
# Head Only: glued to the mask (the live Model/SideHead_<s> sits on it), so its saddle must
# meet the mask over GLUE_MIN_MM2 (faces within GLUE_GAP of the mask surface) and stay
# SLOT_MARGIN clear of the temple strap slot's mouth, and the head must not cut the
# outward sight below what the mask allows (or FOV_MIN out) at any eye elevation within
# +-SIGHT_EL deg (it may sit where the mask already blocks)
GLUE_MIN_MM2, GLUE_GAP = 600.0, 0.3
SIGHT_EL, SLOT_MARGIN = 20, 3.0
side_mod = bpy.data.objects["SideHead_L"].modifiers["SideHead"]
head_only = gn.get_input(side_mod, "Head Only") and not gn.get_input(side_mod, "Pauldron")


def _out_fan(trees, eye, sign, el):
    """Degrees outward from straight ahead until a ray at elevation el hits any tree."""
    ce, se = math.cos(math.radians(el)), math.sin(math.radians(el))
    for a in range(120):
        d = Vector((sign * math.sin(math.radians(a)) * ce, -math.cos(math.radians(a)) * ce, se))  # fmt: skip
        if any(t.ray_cast(eye, d, 400.0)[0] is not None for t in trees):
            return a
    return 120


for s, sign in (("L", 1.0), ("R", -1.0)):
    part = bpy.data.objects.get(f"SideHead_{s}_Print")
    if part is None:
        fails.append(f"SideHead_{s}_Print missing: run side_geo.bake_sides()")
        continue
    sb = bmesh.new()
    sb.from_mesh(part.data)
    side = {"pieces": _pieces(sb), "non_manifold": sum(1 for e in sb.edges if not e.is_manifold),
            "cm3": round(abs(sb.calc_volume()) / 1000, 1)}  # fmt: skip
    sb.free()
    if side["pieces"] != 1 or side["non_manifold"]:
        fails.append(f"SideHead_{s}_Print is {side['pieces']} pieces, {side['non_manifold']} non-manifold edges (want 1, 0)")  # fmt: skip
    if head_only:
        host = bpy.data.objects[f"SideHead_{s}"]
        hidden, host.hide_viewport = host.hide_viewport, False
        bpy.context.view_layer.update()
        ev = host.evaluated_get(bpy.context.evaluated_depsgraph_get())
        hb = bmesh.new()
        hb.from_mesh(ev.data)
        hb.transform(host.matrix_world)
        host.hide_viewport = hidden
        glue = [f for f in hb.faces if tree.find_nearest(f.calc_center_median(), GLUE_GAP)[0] is not None]  # fmt: skip
        area = sum(f.calc_area() for f in glue)
        # the saddle's top where it crosses the slot's mouth (slot gap plus the bridge
        # behind it, where the strap turns back)
        mouth = [f.calc_center_median().z for f in glue
                 if sy - sv["Gap"] / 2 - SLOT_MARGIN <= f.calc_center_median().y <= sy + sv["Gap"] / 2 + sv["Bridge"]]  # fmt: skip
        slot_clear = round(sz - sv["Width"] / 2 - max(mouth), 1) if mouth else None
        htree = BVHTree.FromBMesh(hb)
        hb.free()
        eye = Vector((sign * PUPIL_X, EYEBALL_Y, EYE_Z))
        lost = {}
        for el in range(-SIGHT_EL, SIGHT_EL + 1, 5):
            bare = _out_fan([tree], eye, sign, el)
            withh = _out_fan([tree, htree], eye, sign, el)
            if withh < min(bare, FOV_MIN["out"]):
                lost[el] = (bare, withh)
        side.update({"glue_mm2": round(area), "slot_clear_mm": slot_clear, "sight_lost": lost})
        if area < GLUE_MIN_MM2:
            fails.append(f"SideHead_{s} glue saddle {area:.0f} mm2 on the mask (want >= {GLUE_MIN_MM2:.0f}: sink CTL_MountPose_{s} further)")  # fmt: skip
        if slot_clear is not None and slot_clear < SLOT_MARGIN:
            fails.append(f"SideHead_{s} saddle {slot_clear} mm under the temple slot (want >= {SLOT_MARGIN}: the strap can't get in)")  # fmt: skip
        if lost:
            fails.append(f"SideHead_{s} cuts the outward sight, (elevation: (mask, with head) deg) {lost}")  # fmt: skip
    report[f"side_{s}"] = side

bpy.app.driver_namespace["build_report"] = {"report": report, "fails": fails, "warns": []}
print(f"checks: {report}")
if fails:
    raise AssertionError("checks failed:\n  " + "\n  ".join(fails))
