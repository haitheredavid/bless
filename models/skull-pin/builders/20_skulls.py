# The skulls: a half-outline Control curve and CTL_<Skull>_Cuts / _Adds collections each
# (created once, then user-owned) and a Model host running GN_SkullPin_Relief. Row 1: the
# four species along X, 35 mm apart; row 2: Human versions B and C under the Human. Back of
# the cranium toward -Y, snout / face toward +Y, ~60 mm long. Control objects sit at the
# skull's place for display only: GN reads curve data in skull-local coordinates.
import math

import bpy
from kit import control, gn, scene
from mathutils import Vector

SPACING = 35.0
ROW_2 = -70.0

# Half outlines (x >= 0), from the back of the cranium (0, -30) round to the tip (0, 30).
OUTLINES = {
    "Cerberus": [(0, -30), (6, -28.5), (9.5, -23), (11, -15), (11.5, -8), (8, -3),
                 (6.5, 5), (5.5, 15), (4.5, 24), (2.5, 29), (0, 30)],
    "Ram": [(0, -30), (7, -28), (10, -21), (10.5, -13), (9, -5), (7, 4), (6, 14),
            (5, 22), (3.5, 28), (0, 30)],
    "Raven": [(0, -30), (6, -29), (10, -25), (11, -18), (10, -11), (7, -6), (4, -1),
              (3, 8), (2.2, 18), (1.2, 26), (0, 30)],
    "Human": [(0, -30), (6, -29), (10, -25), (11.5, -17), (11.5, -8), (10.5, 0), (9, 7),
              (7.5, 12), (7, 18), (5.5, 25), (3, 29), (0, 30)],
}  # fmt: skip

# Cuts on the x >= 0 side (GN mirrors them): ("ellipse", cx, cy, rx, ry, tilt_deg),
# ("shape", [(x, y), ...]) closed, for midline cavities drawn slightly past x = 0, or
# ("line", [(x, y), ...]) open: a Groove Width slot (teeth gaps, beak edge).
CUTS = {
    "Cerberus": {"Eye": ("ellipse", 5.2, -5, 2.4, 3.2, 25),
                 "Nostril": ("ellipse", 1.3, 25.0, 0.6, 1.0, 0)},
    "Ram": {"Eye": ("ellipse", 6, -7, 2.4, 3.0, 20),
            "Nostril": ("ellipse", 1.6, 25.5, 0.9, 1.5, 0)},
    "Raven": {"Eye": ("ellipse", 5.5, -15, 3.2, 3.6, 0),
              "Nostril": ("ellipse", 1.1, 10, 0.55, 1.8, 0),
              "Beak_Edge": ("line", [(2.4, 4), (1.7, 14), (0.9, 23)])},
    "Human": {"Eye": ("ellipse", 5, 3, 3.4, 3.0, -10),
              "Nose": ("shape", [(-0.3, 9), (1.6, 12.5), (1.0, 15), (-0.3, 15)]),
              "Mouth": ("line", [(0, 20.5), (3, 20.8), (5.8, 20.2)]),
              "Tooth_1": ("line", [(0.0, 18.8), (0.0, 22.6)]),
              "Tooth_2": ("line", [(1.9, 18.9), (1.8, 22.5)]),
              "Tooth_3": ("line", [(3.7, 19.1), (3.5, 22.2)])},
}  # fmt: skip

# Adds on the x >= 0 side (mirrored): open 3D curves of (x, y, z, radius) points that
# become round tubes. Keep z <= radius where a tube leaves the body so it rests on the bed.
ADDS = {
    "Cerberus": {"Brow": [(2.6, -9.6, 7.0, 1.0), (5.2, -10.2, 7.2, 1.2), (8.0, -8.2, 5.6, 0.9)],
                 "Zygoma": [(8.6, -13, 3.6, 1.1), (10.2, -8, 3.8, 1.3), (8.8, -3.5, 3.2, 1.0)]},
    "Ram": {"Horn": [(3.0, -24, 6.5, 2.4), (8.5, -28.5, 2.2, 2.3), (14.5, -26, 1.6, 2.0),
                     (17.0, -19, 1.2, 1.6), (15.0, -13, 1.0, 1.2), (12.0, -12.5, 0.8, 0.95),
                     (11.2, -15.5, 0.6, 0.8)]},
    "Raven": {"Brow": [(2.8, -19.5, 7.0, 0.9), (5.5, -19.4, 6.4, 1.1), (8.2, -17.5, 4.6, 0.8)]},
    "Human": {"Cheek": [(5.4, 7.6, 4.8, 1.0), (6.8, 8.2, 4.2, 1.1), (7.8, 9.2, 3.2, 0.8)]},
}  # fmt: skip

# Human versions: same outline (copied from CTL_Human_Outline) and adds as the Human, with
# these cut overrides (None drops a default). Bigger teeth, droopy eyes, smaller nose; C
# goes further than B.
HUMAN_VERSIONS = {
    "Human_B": {"at": (SPACING * 0.5, ROW_2), "cuts": {
        "Eye": ("ellipse", 5.0, 3.6, 3.3, 2.7, 28),
        "Nose": ("shape", [(-0.3, 10.0), (1.25, 12.6), (0.8, 14.4), (-0.3, 14.4)]),
        "Mouth": ("line", [(0, 20.8), (3, 21.1), (5.8, 20.5)]),
        "Tooth_1": ("line", [(0.0, 18.0), (0.0, 23.6)]),
        "Tooth_2": ("line", [(2.4, 18.2), (2.3, 23.4)]),
        "Tooth_3": ("line", [(4.7, 18.6), (4.4, 22.8)])}},
    "Human_C": {"at": (SPACING * 1.5, ROW_2), "cuts": {
        "Eye": ("shape", [(2.2, 1.0), (7.8, 4.6), (7.0, 6.6), (4.4, 6.4), (2.0, 3.6)]),
        "Nose": ("shape", [(-0.3, 10.8), (1.0, 12.8), (0.65, 14.0), (-0.3, 14.0)]),
        "Mouth": ("line", [(0, 21.0), (3, 21.3), (5.8, 20.6)]),
        "Tooth_1": ("line", [(1.5, 17.6), (1.4, 24.4)]),
        "Tooth_2": ("line", [(4.4, 18.0), (4.1, 23.6)]),
        "Tooth_3": None}},
}  # fmt: skip


def half_outline(name, pts, at):
    """Bezier half outline: AUTO handles on the outer points, the two axis points meet the
    axis square (horizontal handle outward) and close with a straight segment on x = 0."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.resolution_u = 12
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, (x, y) in zip(sp.bezier_points, pts):
        bp.co = (x, y, 0.0)
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    sp.use_cyclic_u = True
    first, last = sp.bezier_points[0], sp.bezier_points[-1]
    for bp, out in ((first, "handle_right"), (last, "handle_left")):
        bp.handle_left_type = bp.handle_right_type = "FREE"
        setattr(bp, out, bp.co + Vector((2.0, 0.0, 0.0)))
    # closing segment last -> first runs straight down the axis
    span = first.co - last.co
    last.handle_right = last.co + span / 3
    first.handle_left = first.co - span / 3
    obj = bpy.data.objects.new(name, cu)
    obj.location = (*at, 0.0)  # display only: GN reads the curve in ORIGINAL space
    scene.link(obj, scene.control())
    return obj


def copy_outline(name, source, pts, at):
    """A version's outline starts as a copy of the source skull's (hand edits included)."""
    src = bpy.data.objects.get(source)
    if src is None:
        return half_outline(name, pts, at)
    obj = src.copy()
    obj.data = src.data.copy()
    obj.name = obj.data.name = name
    obj.location = (*at, 0.0)
    scene.link(obj, scene.control())
    return obj


def into(coll, obj):
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def cut_curve(name, spec, at):
    if spec[0] == "ellipse":
        _, cx, cy, rx, ry, tilt = spec
        a = math.radians(tilt)
        pts = []
        for k in range(4):
            u, v = rx * math.cos(k * math.pi / 2), ry * math.sin(k * math.pi / 2)
            pts.append((cx + u * math.cos(a) - v * math.sin(a),
                        cy + u * math.sin(a) + v * math.cos(a)))  # fmt: skip
    else:
        pts = spec[1]
    obj = control.curve(name, pts, closed=spec[0] != "line", kind="BEZIER",
                        location=(*at, 0.0))  # fmt: skip
    obj.data.dimensions = "2D"
    obj.data.resolution_u = 12
    return obj


def add_curve(name, pts, at):
    obj = control.curve(name, [p[:3] for p in pts], closed=False, kind="BEZIER",
                        location=(*at, 0.0))  # fmt: skip
    obj.data.resolution_u = 12
    for bp, p in zip(obj.data.splines[0].bezier_points, pts):
        bp.radius = p[3]
    return obj


def control_collection(skull, kind, at, defaults):
    """CTL_<Skull>_<kind> under Control. Each default curve is created once: seeded names
    are recorded on the collection, so curves the user deletes stay deleted. instance_offset
    = the skull's place, which Collection Info (ORIGINAL) subtracts, so curves read in
    skull-local coordinates."""
    name = f"CTL_{skull}_{kind}"
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        coll.instance_offset = (*at, 0.0)
        scene.control().children.link(coll)
    seeded = set(coll.get("seeded", []))
    for part, make in defaults.items():
        obj_name = f"CTL_{skull}_{part}"
        if obj_name in seeded or obj_name in bpy.data.objects:
            seeded.add(obj_name)
            continue
        into(coll, make(obj_name))
        seeded.add(obj_name)
    coll["seeded"] = sorted(seeded)
    return coll


def build_skull(skull, at, outline_factory, cuts, adds):
    outline = control.ensure(f"CTL_{skull}_Outline", outline_factory)
    host = gn.host(f"Skull_{skull}")
    host.location = (*at, 0.0)
    cuts_coll = control_collection(skull, "Cuts", at, {
        part: (lambda n, s=spec: cut_curve(n, s, at))
        for part, spec in cuts.items() if spec is not None})  # fmt: skip
    adds_coll = control_collection(skull, "Adds", at, {
        part: (lambda n, p=pts_: add_curve(n, p, at))
        for part, pts_ in adds.items()})  # fmt: skip
    gn.modifier(host, relief, Outline=outline, Cuts=cuts_coll, Adds=adds_coll)


relief = bpy.data.node_groups["GN_SkullPin_Relief"]
for i, (skull, pts) in enumerate(OUTLINES.items()):
    at = ((i - (len(OUTLINES) - 1) / 2) * SPACING, 0.0)
    build_skull(skull, at, lambda n, p=pts, a=at: half_outline(n, p, a),
                CUTS.get(skull, {}), ADDS.get(skull, {}))  # fmt: skip
for skull, v in HUMAN_VERSIONS.items():
    build_skull(skull, v["at"],
                lambda n, a=v["at"]: copy_outline(n, "CTL_Human_Outline", OUTLINES["Human"], a),
                {**CUTS["Human"], **v["cuts"]}, ADDS["Human"])  # fmt: skip
