"""SDF blob head for cerberus-snarl: the center mask head restyled after the Etsy
"Cerberus Statue" demon dogs (brief.md). Helper module (no NN prefix): builders and live
MCP steps import it.

    GN_SDFBlob          curves (radius = thickness) -> SDF -> fillet/smooth -> mesh
    GN_Snarl_Head       CTL_Head blob curves -> one filleted head, minus CTL_Cuts (Work/Head)
    GN_Snarl_Mask       Work/Head -> wearable half-mask shell + CTL_Teeth (Model/Mask)

Head-local frame (same as cerberus-mask): origin between the pupils, -Y forward (the
wearer's view), Z up. CTL_Head curves sit at object location (0, 0, EYE_HEIGHT).
"""

import math

import bpy
from kit import control, gn, mesh, scene

EYE_HEIGHT = 420.0  # mm, pupils above z=0 (HeadProxy bust on z=0)

# Head parts (head-local mm, last value = radius). mirror=True makes _L/_R twins.
# Wolf-demon proportions from the reference: heavy scowl brow pinched down over the nose
# bridge, horns from the brow corners sweeping up/back, a long wedge muzzle with a near
# straight top line, wrinkled snarl ridges across the bridge, lifted lip flews, fangs.
# fmt: off
HEAD = {
    # compact for a quick print: dome just over the wearer's crown (+118), muzzle reach
    # ~125 mm, horns topping out ~165 above the pupils
    "Cranium": (False, [(0, -10, 40, 62), (0, 30, 58, 68), (0, 70, 48, 56)]),
    # eye band (z -11..+11 around the pupils) kept clear: forehead and brow above it,
    # muzzle root narrower than the IPD, jaw root and cheeks below it
    "Forehead": (False, [(0, -25, 48, 30), (0, 5, 70, 42)]),
    # twin blobs give the flat-topped, boxy wolf muzzle (one tube read as a trunk)
    "Muzzle": (True, [(16, -42, 8, 22), (16, -90, -8, 22), (13, -120, -24, 19)]),
    "Jaw": (True, [(36, -38, -48, 32), (30, -85, -55, 28), (20, -115, -58, 21)]),
    # cheeks wrap the lower face below the sight cones' floor (a plane falling forward
    # Vision Down from each eye), down to Jaw Line; above that floor the cones carve them
    "Cheek": (True, [(72, 0, -30, 24), (58, -35, -55, 22)]),
    # temples close the eye band's side channel between Brow and Cheek behind the eye,
    # > 55 deg off forward from the eyeball (the out sight needs 45), so no cone carves them
    "Temple": (True, [(80, 2, 28, 14), (82, -6, 6, 15), (77, -2, -18, 15)]),
    # heavy overhanging brow, pinched down and forward at the inner ends (the scowl);
    # its underside stays above the eye band (z +11) except where the sight tunnel cuts
    "Brow": (True, [(80, -5, 40, 21), (46, -56, 34, 21), (13, -66, 13, 15)]),
    # angry V: furrow ridges climbing from the brow's inner ends up the forehead
    "Scowl": (True, [(9, -63, 20, 8), (17, -48, 46, 7), (24, -28, 68, 5)]),
    # nose pad: big and forward (the snout's tip), two lobes within the cones' |x| ~21
    "Nose": (True, [(9, -130, -22, 14), (11, -138, -31, 12)]),
    "Flews": (True, [(48, -35, -65, 19), (40, -80, -78, 16), (24, -112, -72, 12)]),
    # horns and ears stay forward of Mask Back (y 10) so the cut leaves them whole
    # 0.88x about the root, 0.9x radius (2026-10-30): the tips set the back-down print's
    # Y span, 255 of 256 failed Bambu's upload edge check
    "Horn": (True, [(46, -18, 52, 16), (61.8, -12.7, 80.2, 10.8), (68.9, -5.7, 108.3, 7.2),
                    (63.6, -2.2, 133, 4.5), (53, -0.4, 147, 2.9)]),
    "Ear": (True, [(74, -8, 46, 13), (90, -2, 76, 7), (98, 0, 98, 3)]),
    # ridge centres sit just under the Muzzle's top surface (z + r) so they stand proud
    "Snarl_1": (False, [(-30, -58, 4, 5.5), (0, -62, 21, 6.5), (30, -58, 4, 5.5)]),
    "Snarl_2": (False, [(-30, -72, -2, 5.5), (0, -76, 17, 6.5), (30, -72, -2, 5.5)]),
    "Snarl_3": (False, [(-28, -86, -8, 5), (0, -90, 12, 6), (28, -86, -8, 5)]),
}

# Cutters (Control/CTL_Cuts), subtracted from the blended head unfilleted. Socket: the
# narrow almond under the scowl, slanting up and out. Eye: the sight tunnel on the pupil
# (x = IPD / 2), from in front of the brow back toward the face.
CUTS = {
    "Socket": (True, [(12, -72, 0, 10), (31, -68, 4, 14), (52, -54, 12, 9)]),
    "Eye": (True, [(31.5, -90, 1, 16), (31.5, -5, 0, 16)]),
    # nostrils: commas into the nose pad (front skin y ~-149), angled back and out; wide
    # and shallow (~3.5 mm) so the 1 mm-voxel inner wall can follow them
    "Nostril": (True, [(8, -154, -33, 4.5), (11, -150, -31, 4)]),
    # forehead: a central crease between the scowl ridges and two frown furrows across
    # the dome, dipping to the middle; soft U grooves (r 3.5) 1.6 mm deep: centres 1.9 mm
    # outside the snapped skin
    # end points r 1.6 (< the 1.9 mm centre offset): grooves fade out instead of ending
    # in a deep cap where the skin curves away (those punched through the shell)
    "Crease": (False, [(0, -79, 24, 1.6), (0, -74, 36, 3.5), (0, -73.5, 48, 3.5), (0, -70.7, 60, 1.6)]),
    "Furrow_1": (False, [(-34, -66.4, 52.5, 1.6), (-22, -69.9, 49.5, 3.5), (-10, -72.9, 46.5, 3.5),
                         (0, -73.9, 44, 3.5), (10, -72.9, 46.5, 3.5), (22, -70, 49.5, 3.5),
                         (34, -66.4, 52.5, 1.6)]),
    "Furrow_2": (False, [(-34, -56.7, 66.5, 1.6), (-22, -65.1, 63.5, 3.5), (-10, -69.7, 60.5, 3.5),
                         (0, -71.4, 58, 3.5), (10, -69.7, 60.5, 3.5), (22, -65.1, 63.5, 3.5),
                         (34, -56.7, 66.5, 1.6)]),
    # snarl: grooves across the muzzle bridge, bowing back toward the stop at the sides;
    # soft U grooves (r 3.5) 1.6 mm deep: centres 1.9 mm above the snapped skin
    "Wrinkle_1": (False, [(-18, -75.5, 24.1, 1.6), (-9, -77.8, 23.8, 3.5), (0, -80, 23.8, 3.5),
                          (9, -77.8, 23.9, 3.5), (18, -75.5, 24.1, 1.6)]),
    "Wrinkle_2": (False, [(-18, -85.5, 19.4, 1.6), (-9, -87.8, 19.3, 3.5), (0, -90, 19.7, 3.5),
                          (9, -87.8, 19.3, 3.5), (18, -85.5, 19.4, 1.6)]),
    "Wrinkle_3": (False, [(-18, -95.5, 15.5, 1.6), (-9, -97.8, 14.5, 3.5), (0, -100, 10.9, 3.5),
                          (9, -97.8, 14.5, 3.5), (18, -95.5, 15.5, 1.6)]),
    "Wrinkle_4": (False, [(-18, -105.5, 10.4, 1.6), (-9, -107.8, 8.1, 3.5), (0, -110, 4.4, 3.5),
                          (9, -107.8, 8.1, 3.5), (18, -105.5, 10.4, 1.6)]),
}

# Teeth (Control/CTL_Teeth), unioned onto the mask after shelling: the Lip Line cut would
# take them otherwise. Canines root in the muzzle side wall just above the Lip Line
# (z -68), inside the sight cones' inner face (x ~24 at y -100), and hang below it;
# tips >= 2.4 mm radius.
TEETH = {
    "Fang": (True, [(22, -100, -62, 6), (21, -98, -95, 2.4)]),
    # incisors on the front lip rim (roots 3.5 mm inside the front skin at z -64)
    "Incisor_1": (True, [(5, -125.6, -63, 2.8), (5, -126.1, -76, 1.4)]),
    "Incisor_2": (True, [(12, -129.8, -63, 2.8), (12, -130.3, -76, 1.4)]),
}

# Mane (Control/CTL_Mane): tufts framing the face, rooted in the outer brow and dome
# sides and hanging down and out; unioned after shelling like the teeth (so the Jaw Line
# and Mask Back cuts leave them), clear of the face (cheek gap >= 25 mm) and outside the
# sight cones (> 60 deg off forward from the eye). Three a side, curving down then
# flicking out like fur clumps (straight hanging ones read as icicles), slim for weight.
MANE = {
    "Tuft_1": (True, [(80, -22, 22, 5.5), (87, -20, 6, 4.2), (95, -17, -6, 3), (103, -14, -11, 1.6)]),
    "Tuft_2": (True, [(86, -8, 30, 5.5), (94, -6, 13, 4.4), (102, -3, 3, 3), (109, 0, 0, 1.6)]),
    "Tuft_3": (True, [(91, 2, 44, 5.5), (99, 4, 31, 4.2), (106, 6, 23, 2.8), (111, 8, 22, 1.6)]),
}

# Parked (Control/CTL_Parked): kept but not built; move a curve to CTL_Head to use it.
# Cheeks were parked here 2026-10-30 (flaps at Jaw Line -25) and came back with the
# lower Jaw Line.
PARKED = {}
# fmt: on


def blob(name: str, coll, pts, replace: bool = False) -> bpy.types.Object:
    """A Bezier blob curve through (x, y, z, radius) points, AUTO handles, at the eye
    origin. Control is user-owned: created once; replace=True rebuilds it from pts."""
    obj = bpy.data.objects.get(name)
    if obj is not None and replace:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.curves.remove(data)
        obj = None
    if obj is None:
        obj = control.curve(name, [p[:3] for p in pts], closed=False, kind="BEZIER",
                            location=(0, 0, EYE_HEIGHT))  # fmt: skip
        for bp, p in zip(obj.data.splines[0].bezier_points, pts):
            bp.radius = p[3]
        obj.data.bevel_depth = 0  # the curve shows as a line; GN draws the volume
        scene.link(obj, coll)
    return obj


def _controls(coll, parts: dict, replace: bool) -> None:
    for part, (mirror, pts) in parts.items():
        if mirror:
            blob(f"CTL_{part}_L", coll, pts, replace)
            blob(f"CTL_{part}_R", coll, [(-x, y, z, r) for x, y, z, r in pts], replace)
        else:
            blob(f"CTL_{part}", coll, pts, replace)


def head_controls(replace: bool = False) -> dict[str, bpy.types.Collection]:
    """Control/CTL_Head, CTL_Cuts, CTL_Teeth, CTL_Mane and CTL_Parked with their default blobs
    (missing ones only, unless replace). CTL_Parked is read by nothing: parts kept for
    later. Move a curve into CTL_Head to bring it back."""
    out = {}
    for key, parts in (("head", HEAD), ("cuts", CUTS), ("teeth", TEETH), ("mane", MANE), ("parked", PARKED)):  # fmt: skip
        out[key] = scene.collection(f"CTL_{key.title()}", scene.control())
        _controls(out[key], parts, replace)
    return out


def blob_group() -> bpy.types.GeometryNodeTree:
    """GN_SDFBlob: curves (radius = thickness) -> points -> SDF -> fillet -> smooth -> mesh."""
    t = gn.tree("GN_SDFBlob")
    if gn.current(t, __file__):
        return t
    t = gn.tree("GN_SDFBlob", reset=True)
    gn.input(t, "Geometry", "GEOMETRY")
    gn.input(t, "Voxel Size", "FLOAT", 2.0, min=0.5, max=10.0, description="SDF resolution, mm")
    gn.input(t, "Fillet", "INT", 4, min=0, max=40, description="Fillet iterations: fills creases where blobs meet")  # fmt: skip
    gn.input(t, "Smooth", "INT", 1, min=0, max=10, description="Mean-filter iterations")
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    with gn.stage(t, "1 · Curves to radius points"):
        step = gn.node(t, "ShaderNodeMath", "point spacing = voxel / 2", props={"operation": "MULTIPLY"})  # fmt: skip
        gn.link(t, gin, "Voxel Size", step, 0)
        step.inputs[1].default_value = 0.5
        pts = gn.node(t, "GeometryNodeCurveToPoints", props={"mode": "LENGTH"})
        gn.link(t, gin, "Geometry", pts, "Curve")
        gn.link(t, step, 0, pts, "Length")
        rad = gn.node(t, "GeometryNodeInputNamedAttribute", props={"data_type": "FLOAT"}, Name="radius")  # fmt: skip
    with gn.stage(t, "2 · SDF union, re-banded, fillet, smooth"):
        sdf = gn.node(t, "GeometryNodePointsToSDFGrid")
        gn.link(t, pts, "Points", sdf, "Points")
        gn.link(t, rad, "Attribute", sdf, "Radius")
        gn.link(t, gin, "Voxel Size", sdf, "Voxel Size")
        # Points to SDF leaves a band too thin for Fillet/Mean (they tear holes);
        # meshing and re-voxelising rebuilds it.
        raw = gn.node(t, "GeometryNodeGridToMesh")
        gn.link(t, sdf, "SDF Grid", raw, "Grid")
        band = gn.node(t, "GeometryNodeMeshToSDFGrid", Band_Width=6)
        gn.link(t, raw, "Mesh", band, "Mesh")
        gn.link(t, gin, "Voxel Size", band, "Voxel Size")
        fil = gn.node(t, "GeometryNodeSDFGridFillet")
        gn.link(t, band, "SDF Grid", fil, "Grid")
        gn.link(t, gin, "Fillet", fil, "Iterations")
        mean = gn.node(t, "GeometryNodeSDFGridMean", Width=1)
        gn.link(t, fil, "Grid", mean, "Grid")
        gn.link(t, gin, "Smooth", mean, "Iterations")
    with gn.stage(t, "3 · Mesh"):
        mesh = gn.node(t, "GeometryNodeGridToMesh")
        gn.link(t, mean, "Grid", mesh, "Grid")
        smooth = gn.node(t, "GeometryNodeSetShadeSmooth")
        gn.link(t, mesh, "Mesh", smooth, "Geometry")
        gn.link(t, smooth, "Geometry", gout, "Geometry")
    gn.arrange(t)
    gn.stamp(t, __file__)
    return t


def _collection_blob(t, coll, voxel, fillet=None, smooth=None):
    """Collection's curves (world placement) through GN_SDFBlob; fillet/smooth are
    group-input sockets or constants."""
    ci = gn.node(t, "GeometryNodeCollectionInfo", coll.name, props={"transform_space": "RELATIVE"})  # fmt: skip
    ci.inputs["Collection"].default_value = coll
    real = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, ci, "Instances", real, "Geometry")
    b = gn.node(t, "GeometryNodeGroup")
    b.node_tree = blob_group()
    gn.link(t, real, "Geometry", b, "Geometry")
    for k, v in (("Voxel Size", voxel), ("Fillet", fillet), ("Smooth", smooth)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], b, k)
        elif v is not None:
            b.inputs[k].default_value = v
    return b


def _vision_inputs(t):
    """The sight-cone angles; GN_Snarl_Head carves with them, GN_Snarl_Mask keeps its
    face liner out of them (same params keys, so both follow one params.toml value)."""
    for name, deg, desc in (("Vision Out", 50.0, "outward"), ("Vision In", 4.0, "toward the nose"),
                            ("Vision Up", 15.0, "upward"), ("Vision Down", 46.0, "downward")):  # fmt: skip
        gn.input(t, name, "FLOAT", deg, min=0.0, max=80.0, description=f"Sight cone half-angle {desc} from straight ahead, degrees")  # fmt: skip


def head_group(head, cuts) -> bpy.types.GeometryNodeTree:
    """GN_Snarl_Head: CTL_Head curves blended into one head, minus the CTL_Cuts cutters
    (built at the finer Detail Voxel Size) and the sight cones, then re-voxelised and
    mean-filtered so every cut edge (creases, wrinkles, sockets, the cone-flattened muzzle
    sides) rounds off."""
    t = gn.tree("GN_Snarl_Head", reset=True)
    gn.input(t, "Head Voxel Size", "FLOAT", 2.0, min=0.5, max=10.0, description="SDF resolution, mm")  # fmt: skip
    gn.input(t, "Head Fillet", "INT", 14, min=0, max=40, description="Fillet iterations where parts meet")  # fmt: skip
    gn.input(t, "Head Smooth", "INT", 3, min=0, max=10, description="Mean-filter iterations")  # fmt: skip
    gn.input(t, "Detail Voxel Size", "FLOAT", 0.8, min=0.3, max=3.0, description="Resolution of the cutters and the detail pass, mm")  # fmt: skip
    gn.input(t, "Detail Smooth", "INT", 2, min=0, max=10, description="Mean-filter iterations that round the cut edges")  # fmt: skip
    _vision_inputs(t)
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    dvox = (gin, "Detail Voxel Size")
    with gn.stage(t, "1 · Blend head blobs"):
        body = _collection_blob(t, head, (gin, "Head Voxel Size"), (gin, "Head Fillet"), (gin, "Head Smooth"))  # fmt: skip
    with gn.stage(t, "2 · Cutters (no fillet: cuts keep their shape), sight cones"):
        cut = _collection_blob(t, cuts, dvox, 0, 0)
        cones = [(c, "Convex Hull") for c in _vision_cones(t, gin)]
    with gn.stage(t, "3 · Subtract, round the cut edges"):
        diff = _bool(t, "DIFFERENCE", (body, "Geometry"), (cut, "Geometry"), *cones, label="head - cuts - cones")  # fmt: skip
        zero = _math(t, "MULTIPLY", dvox, 0.0, "surface (0)")
        # the mean filter reaches ~1 voxel per iteration: a 12-voxel band keeps it from
        # running off the band edge (6 iterations in the default 6-voxel band tore holes)
        dband = _math(t, "ADD", (gin, "Detail Smooth"), 6.0, "band: smooth + 6")
        soft = _offset_mesh(t, (diff, "Mesh"), dvox, (zero, 0), (dband, 0), mean=(gin, "Detail Smooth"))  # fmt: skip
        smooth = gn.node(t, "GeometryNodeSetShadeSmooth")
        gn.link(t, soft, "Mesh", smooth, "Geometry")
        gn.link(t, smooth, "Geometry", gout, "Geometry")
    gn.arrange(t)
    return t


def _bool(t, op, a, *bs, label=""):
    """Manifold mesh boolean: a (op) every b. Each arg is a (node, socket) pair.
    DIFFERENCE reads Mesh 1 minus Mesh 2; INTERSECT/UNION read only the multi-input
    Mesh 2 (Mesh 1 is disabled), so a goes there too."""
    n = gn.node(t, "GeometryNodeMeshBoolean", label, props={"operation": op, "solver": "MANIFOLD"})  # fmt: skip
    first = "Mesh 1" if op == "DIFFERENCE" else "Mesh 2"
    gn.link(t, a[0], a[1], n, first)
    for b in bs:
        gn.link(t, b[0], b[1], n, "Mesh 2")
    return n


def _drop_fragments(t, mesh):
    """Delete mesh islands under 25% of the biggest one's area: loose bits, and the
    inner skins of voids the wall offset sealed inside thin features (filled back)."""
    island = gn.node(t, "GeometryNodeInputMeshIsland")
    area = gn.node(t, "GeometryNodeInputMeshFaceArea")
    acc = gn.node(t, "GeometryNodeAccumulateField", "area per piece", props={"data_type": "FLOAT", "domain": "FACE"})  # fmt: skip
    gn.link(t, area, "Area", acc, "Value")
    gn.link(t, island, "Island Index", acc, "Group ID")
    stat = gn.node(t, "GeometryNodeAttributeStatistic", props={"data_type": "FLOAT", "domain": "FACE"})  # fmt: skip
    gn.link(t, mesh[0], mesh[1], stat, "Geometry")
    gn.link(t, acc, "Total", stat, "Attribute")
    quarter = _math(t, "MULTIPLY", (stat, "Max"), 0.25)
    small = gn.node(t, "FunctionNodeCompare", props={"data_type": "FLOAT", "operation": "LESS_THAN"})  # fmt: skip
    gn.link(t, acc, "Total", small, "A")
    gn.link(t, quarter, 0, small, "B")
    drop = gn.node(t, "GeometryNodeDeleteGeometry", "drop loose fragments", props={"domain": "FACE"})  # fmt: skip
    gn.link(t, mesh[0], mesh[1], drop, "Geometry")
    gn.link(t, small, "Result", drop, "Selection")
    return drop


def _offset_mesh(t, geo, voxel, distance, band=None, mean=None):
    """Mesh -> SDF at `voxel` -> mesh at `distance` (mm; + grows, - shrinks). `band` (a
    (node, socket) pair, voxels) must reach |distance|. `mean` (iterations: an int or a
    (node, socket) pair) box-filters the SDF first; only on solids: it erases thin walls."""
    sdf = gn.node(t, "GeometryNodeMeshToSDFGrid", Band_Width=6)
    gn.link(t, geo[0], geo[1], sdf, "Mesh")
    gn.link(t, voxel[0], voxel[1], sdf, "Voxel Size")
    if band is not None:
        gn.link(t, band[0], band[1], sdf, "Band Width")
    grid = (sdf, "SDF Grid")
    if mean is not None:
        f = gn.node(t, "GeometryNodeSDFGridMean", Width=1)
        if isinstance(mean, tuple):
            gn.link(t, mean[0], mean[1], f, "Iterations")
        else:
            f.inputs["Iterations"].default_value = mean
        gn.link(t, sdf, "SDF Grid", f, "Grid")
        grid = (f, "Grid")
    m = gn.node(t, "GeometryNodeGridToMesh")
    gn.link(t, grid[0], grid[1], m, "Grid")
    gn.link(t, distance[0], distance[1], m, "Threshold")
    return m


def _math(t, op, a, b, label=""):
    n = gn.node(t, "ShaderNodeMath", label, props={"operation": op})
    for i, v in enumerate((a, b)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], n, i)
        else:
            n.inputs[i].default_value = v
    return n


PUPIL_X, EYEBALL_Y = 31.5, 10.0  # IPD 63; eyeball centre ~10 mm behind the eye plane
CONE_DEPTH = 250.0  # mm forward of the eyeball; reaches past the snout tip
CONE_RIM = 32  # points on the far rim: enough that the hull's walls read as curved


def _vision_cones(t, gin):
    """Sight cones from each eyeball centre: apex + CONE_RIM points on a far rim that is
    a quarter-ellipse per quadrant through the Vision Out/In/Up/Down angles (degrees from
    straight ahead), convex-hulled. Elliptical, not a pyramid: the carved faces curve
    instead of reading as flat boards, and the diagonals (out-and-down) leave more cheek,
    while the four axis angles (what checks.py measures) stay exact. The left eye is the
    right one's points mirrored (hulled after mirroring, so normals stay outward)."""

    def tan_l(name):
        r = _math(t, "RADIANS", (gin, name), 0.0)
        tn = _math(t, "TANGENT", (r, 0), 0.0)
        return _math(t, "MULTIPLY", (tn, 0), CONE_DEPTH, f"{name} offset")

    def pick(sign_of, pos, neg, label):
        """(sign_of > 0 ? pos : neg), as a float: neg + step * (pos - neg)."""
        step = _math(t, "GREATER_THAN", sign_of, 0.0, f"{label} > 0")
        span = _math(t, "SUBTRACT", (pos, 0), (neg, 0))
        return _math(t, "ADD", (neg, 0), (_math(t, "MULTIPLY", (step, 0), (span, 0)), 0), label)

    out, inn = tan_l("Vision Out"), tan_l("Vision In")
    up, down = tan_l("Vision Up"), tan_l("Vision Down")
    idx = gn.node(t, "GeometryNodeInputIndex")
    # point 0 is the apex; 1..CONE_RIM go round the rim
    ang = _math(t, "MULTIPLY", (idx, "Index"), 6.283185307 / CONE_RIM, "rim angle")
    c = _math(t, "COSINE", (ang, 0), 0.0)
    s = _math(t, "SINE", (ang, 0), 0.0)
    x = _math(t, "MULTIPLY", (c, 0), (pick((c, 0), out, inn, "out | in"), 0), "x")
    z = _math(t, "MULTIPLY", (s, 0), (pick((s, 0), up, down, "up | down"), 0), "z")
    rim = _math(t, "GREATER_THAN", (idx, "Index"), 0.5, "rim? (0 = apex)")
    xyz = gn.node(t, "ShaderNodeCombineXYZ")
    gn.link(t, x, 0, xyz, "X")
    xyz.inputs["Y"].default_value = -CONE_DEPTH
    gn.link(t, z, 0, xyz, "Z")
    pos = gn.node(t, "ShaderNodeVectorMath", props={"operation": "SCALE"})
    gn.link(t, xyz, "Vector", pos, 0)
    gn.link(t, rim, 0, pos, "Scale")
    pts = gn.node(t, "GeometryNodePoints", Count=CONE_RIM + 1)
    gn.link(t, pos, "Vector", pts, "Position")
    right = _transform_const(t, (pts, "Points"), (PUPIL_X, EYEBALL_Y, EYE_HEIGHT), (1, 1, 1))
    left = _transform_const(t, (pts, "Points"), (-PUPIL_X, EYEBALL_Y, EYE_HEIGHT), (-1, 1, 1))
    hulls = []
    for side in (right, left):
        h = gn.node(t, "GeometryNodeConvexHull")
        gn.link(t, side, "Geometry", h, "Geometry")
        hulls.append(h)
    return hulls


def _transform_const(t, geo, translation, scale):
    n = gn.node(t, "GeometryNodeTransform")
    gn.link(t, geo[0], geo[1], n, "Geometry")
    n.inputs["Translation"].default_value = translation
    n.inputs["Scale"].default_value = scale
    return n


def _box(t, y, z):
    """A 1 m cube centred at (0, y, z): each a (node, socket) pair or a constant."""
    cube = gn.node(t, "GeometryNodeMeshCube", Size=(1000.0, 1000.0, 1000.0))
    tr = gn.node(t, "GeometryNodeTransform")
    gn.link(t, cube, "Mesh", tr, "Geometry")
    xyz = gn.node(t, "ShaderNodeCombineXYZ")
    for k, v in (("Y", y), ("Z", z)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], xyz, k)
        else:
            xyz.inputs[k].default_value = v
    gn.link(t, xyz, "Vector", tr, "Translation")
    return tr


# strap slot cutter centre |x| and length: spans the side lobes' outer wall (|x| 92-101 at
# the slot) and nothing inside |x| 75
STRAP_X, STRAP_SPAN = 100.0, 50.0


def _strap_slots(t, gin):
    """Strap slots, one stadium prism (Strap Gap wide in Y, Strap Width long) placed three
    times, all Strap Bridge ahead of the Mask Back edge so the strap goes in through the
    slot and out the open back: a temple slot a side (cut along X through the upper lobe,
    Strap Height above the pupils) and a crown slot (cut down through the dome on the
    midline, Crown Height above the pupils) for the over-the-head strap."""
    half_gap = _math(t, "MULTIPLY", (gin, "Strap Gap"), 0.5, "slot radius")
    reach = _math(t, "MULTIPLY", (_math(t, "SUBTRACT", (gin, "Strap Width"), (gin, "Strap Gap")), 0), 0.5, "slot end centres ±z")  # fmt: skip
    cyl = gn.node(t, "GeometryNodeMeshCylinder", Vertices=24, Depth=STRAP_SPAN)
    gn.link(t, half_gap, 0, cyl, "Radius")
    ends = gn.node(t, "GeometryNodeJoinGeometry")
    for sign in (1.0, -1.0):
        dz = gn.node(t, "ShaderNodeCombineXYZ")
        gn.link(t, _math(t, "MULTIPLY", (reach, 0), sign), 0, dz, "Z")
        tr = gn.node(t, "GeometryNodeTransform", Rotation=(0.0, math.pi / 2, 0.0))
        gn.link(t, cyl, "Mesh", tr, "Geometry")
        gn.link(t, dz, "Vector", tr, "Translation")
        gn.link(t, tr, "Geometry", ends, "Geometry")
    hull = gn.node(t, "GeometryNodeConvexHull")
    gn.link(t, ends, "Geometry", hull, "Geometry")
    y = _math(t, "SUBTRACT", (_math(t, "SUBTRACT", (gin, "Mask Back"), (gin, "Strap Bridge")), 0), (half_gap, 0), "slot centre y")  # fmt: skip
    z = _math(t, "ADD", (gin, "Strap Height"), EYE_HEIGHT, "slot centre z")
    slots = gn.node(t, "GeometryNodeJoinGeometry", "strap slots")
    for x in (STRAP_X, -STRAP_X):
        at = gn.node(t, "ShaderNodeCombineXYZ", X=x)
        gn.link(t, y, 0, at, "Y")
        gn.link(t, z, 0, at, "Z")
        tr = gn.node(t, "GeometryNodeTransform")
        gn.link(t, hull, "Convex Hull", tr, "Geometry")
        gn.link(t, at, "Vector", tr, "Translation")
        gn.link(t, tr, "Geometry", slots, "Geometry")
    # crown: the prism turned about Y, so it cuts along Z and its length runs along X
    cz = _math(t, "ADD", (gin, "Crown Height"), EYE_HEIGHT, "crown slot centre z")
    at = gn.node(t, "ShaderNodeCombineXYZ")
    gn.link(t, y, 0, at, "Y")
    gn.link(t, cz, 0, at, "Z")
    tr = gn.node(t, "GeometryNodeTransform", Rotation=(0.0, math.pi / 2, 0.0))
    gn.link(t, hull, "Convex Hull", tr, "Geometry")
    gn.link(t, at, "Vector", tr, "Translation")
    gn.link(t, tr, "Geometry", slots, "Geometry")
    return slots


def face_group(proxy) -> bpy.types.GeometryNodeTree:
    """GN_Snarl_FaceOffsets (on Work/FaceOffsets): HeadProxy grown by Face Clear (the face
    cavity) and by Face Clear + Wall (the liner's target), joined; the second tagged
    `wall_offset`. Its own object so Blender caches it: mask and head edits don't redo
    these two big offsets (~1.3 s), only Face Clear / Wall / Mask Voxel Size changes do."""
    t = gn.tree("GN_Snarl_FaceOffsets", reset=True)
    gn.input(t, "Mask Voxel Size", "FLOAT", 1.5, min=0.5, max=5.0, description="Shell SDF resolution, mm")  # fmt: skip
    gn.input(t, "Wall", "FLOAT", 2.4, min=1.6, max=6.0, description="Shell thickness, mm")
    gn.input(t, "Face Clear", "FLOAT", 6.0, min=2.0, max=15.0, description="Gap to the face proxy (foam + clearance), mm")  # fmt: skip
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    vox = (gin, "Mask Voxel Size")
    with gn.stage(t, "1 · Face proxy grown by Face Clear, and by Face Clear + Wall"):
        pi = gn.node(t, "GeometryNodeObjectInfo", "HeadProxy", props={"transform_space": "RELATIVE"})  # fmt: skip
        pi.inputs["Object"].default_value = proxy
        fband = _math(t, "ADD", (_math(t, "DIVIDE", (gin, "Face Clear"), vox, "clear / voxel"), 0), 3.0)  # fmt: skip
        face = _offset_mesh(t, (pi, "Geometry"), vox, (gin, "Face Clear"), (fband, 0))
        cw = _math(t, "ADD", (gin, "Face Clear"), (gin, "Wall"), "clear + wall")
        cwband = _math(t, "ADD", (_math(t, "DIVIDE", (cw, 0), vox, "(clear + wall) / voxel"), 0), 3.0)  # fmt: skip
        face_w = _tag(t, (_offset_mesh(t, (pi, "Geometry"), vox, (cw, 0), (cwband, 0)), "Mesh"), "wall_offset")  # fmt: skip
        j = gn.node(t, "GeometryNodeJoinGeometry")
        gn.link(t, face, "Mesh", j, "Geometry")
        gn.link(t, face_w, "Geometry", j, "Geometry")
        gn.link(t, j, "Geometry", gout, "Geometry")
    gn.arrange(t)
    gn.prune(t)
    return t


def _tag(t, geo, name):
    """Store a True boolean point attribute `name` (Join fills it False elsewhere)."""
    n = gn.node(t, "GeometryNodeStoreNamedAttribute", f"tag: {name}",
                props={"data_type": "BOOLEAN", "domain": "POINT"}, Name=name, Value=True)  # fmt: skip
    gn.link(t, geo[0], geo[1], n, "Geometry")
    return n


def mask_group(head_obj, faces_obj, cuts, teeth, mane) -> bpy.types.GeometryNodeTree:
    """GN_Snarl_Mask: the Work/Head solid (already carved by the sight cones) as a
    wearable half mask. Outer grown to clear the face by Face Clear + Wall, hollowed to
    Wall, minus the face cavity (both offsets come from Work/FaceOffsets), everything
    behind Mask Back, below Lip Line forward
    of Muzzle Start (cuts through the hollow muzzle: mouth free) and below Jaw Line
    behind it, then the eye cutters again so the sight tunnels pierce the inner wall,
    and the temple and crown strap slots. Forward of Palate Back the hollow stops a Wall
    above Lip Line, so the muzzle keeps a palate floor the teeth root in. Teeth and mane
    tufts are added, then a Min Wall opening removes anything thinner."""
    t = gn.tree("GN_Snarl_Mask", reset=True)
    gn.input(t, "Mask Voxel Size", "FLOAT", 1.5, min=0.5, max=5.0, description="Shell SDF resolution, mm")  # fmt: skip
    gn.input(t, "Wall", "FLOAT", 2.4, min=1.6, max=6.0, description="Shell thickness, mm")
    gn.input(t, "Mask Back", "FLOAT", 10.0, min=-40.0, max=80.0, description="Mask is cut off behind this Y (head-local, pupils at 0), mm")  # fmt: skip
    gn.input(t, "Lip Line", "FLOAT", -68.0, min=-120.0, max=0.0, description="Forward of Muzzle Start the mask ends at this Z (head-local); opens the hollow muzzle, mm")  # fmt: skip
    gn.input(t, "Muzzle Start", "FLOAT", -30.0, min=-80.0, max=0.0, description="Lip Line applies forward of this Y, Jaw Line behind it, mm")  # fmt: skip
    gn.input(t, "Jaw Line", "FLOAT", -35.0, min=-120.0, max=0.0, description="Behind Muzzle Start the mask ends at this Z (head-local), mm")  # fmt: skip
    gn.input(t, "Palate Back", "FLOAT", -45.0, min=-120.0, max=0.0, description="The muzzle has a floor (palate, one Wall thick on Lip Line) forward of this Y; behind it the mouth is open, mm")  # fmt: skip
    gn.input(t, "Strap Height", "FLOAT", 60.0, min=20.0, max=120.0, description="Strap slot centre above the pupils (head-local Z), mm")  # fmt: skip
    gn.input(t, "Strap Width", "FLOAT", 25.0, min=10.0, max=40.0, description="Strap slot length: the strap's width, mm")  # fmt: skip
    gn.input(t, "Strap Gap", "FLOAT", 4.0, min=2.0, max=8.0, description="Strap slot gap: the strap's thickness plus clearance, mm")  # fmt: skip
    gn.input(t, "Strap Bridge", "FLOAT", 8.0, min=4.0, max=20.0, description="Wall left between the strap slot and the Mask Back edge, mm")  # fmt: skip
    gn.input(t, "Crown Height", "FLOAT", 120.0, min=60.0, max=160.0, description="Crown strap slot centre above the pupils (head-local Z): the dome top at the back edge, mm")  # fmt: skip
    _vision_inputs(t)
    gn.input(t, "Min Wall", "FLOAT", 1.6, min=0.8, max=4.0, description="Anything thinner is removed by the finishing pass, mm")  # fmt: skip
    gn.input(t, "Finish Voxel Size", "FLOAT", 0.5, min=0.2, max=2.0, description="Finishing pass resolution (<= Min Wall / 2 to resolve it), mm")  # fmt: skip
    gn.input(t, "Min Wall Pass", "BOOL", True, description="Run the thin-wall trim (about two thirds of the mask's time); off for quick previews, on for checks and print")  # fmt: skip
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    vox = (gin, "Mask Voxel Size")
    with gn.stage(t, "1 · Head and face offsets"):
        hi = gn.node(t, "GeometryNodeObjectInfo", "Head", props={"transform_space": "RELATIVE"})  # fmt: skip
        hi.inputs["Object"].default_value = head_obj
        fi = gn.node(t, "GeometryNodeObjectInfo", "FaceOffsets", props={"transform_space": "RELATIVE"})  # fmt: skip
        fi.inputs["Object"].default_value = faces_obj
        attr = gn.node(t, "GeometryNodeInputNamedAttribute", props={"data_type": "BOOLEAN"}, Name="wall_offset")  # fmt: skip
        sep = gn.node(t, "GeometryNodeSeparateGeometry", props={"domain": "POINT"})
        gn.link(t, fi, "Geometry", sep, "Geometry")
        gn.link(t, attr, "Attribute", sep, "Selection")
        face_w, face = (sep, "Selection"), (sep, "Inverted")
    with gn.stage(t, "2 · Sight cones (Work/Head is already carved by them; the liner stays out)"):
        cones = [(c, "Convex Hull") for c in _vision_cones(t, gin)]
    with gn.stage(t, "3 · Face liner: outer at least Face Clear + Wall off the face"):
        # where the head comes closer to the face than clear + wall (temples, beside the
        # nose under the funnels), grow it out to that offset; not in the sight cones,
        # not below Jaw Line (keeps the mouth open), and only within a wall of the head
        wband = _math(t, "ADD", (_math(t, "DIVIDE", (gin, "Wall"), vox, "wall / voxel"), 0), 3.0)  # fmt: skip
        grown = _offset_mesh(t, (hi, "Geometry"), vox, (gin, "Wall"), (wband, 0))
        lz = _math(t, "ADD", (gin, "Jaw Line"), EYE_HEIGHT - 500.0, "below Jaw Line centre z")
        below = _box(t, 0.0, (lz, 0))
        near = _bool(t, "INTERSECT", face_w, (grown, "Mesh"), label="face offset near the head")  # fmt: skip
        liner = _bool(t, "DIFFERENCE", (near, "Mesh"), *cones, (below, "Geometry"), label="liner")  # fmt: skip
        outer = _bool(t, "UNION", (hi, "Geometry"), (liner, "Mesh"), label="outer")
    with gn.stage(t, "4 · Inner surface"):
        neg = _math(t, "MULTIPLY", (gin, "Wall"), -1.0, "-wall")
        hollow = _offset_mesh(t, (outer, "Mesh"), vox, (neg, 0), (wband, 0))
        # palate: forward of Palate Back the hollow stops a Wall above Lip Line, so the Lip
        # Line cut leaves a floor instead of opening the muzzle
        py = _math(t, "SUBTRACT", (gin, "Palate Back"), 500.0, "palate box centre y")
        pz = _math(t, "ADD", (_math(t, "ADD", (gin, "Lip Line"), (gin, "Wall")), 0), EYE_HEIGHT - 500.0, "palate box centre z")  # fmt: skip
        inner = _bool(t, "DIFFERENCE", (hollow, "Mesh"), (_box(t, (py, 0), (pz, 0)), "Geometry"), label="hollow above the palate")  # fmt: skip
    with gn.stage(t, "5 · Lip, jaw and back clips, strap slots"):
        # forward of Muzzle Start: everything below Lip Line (a flat cut through the
        # hollow muzzle leaves full-wall rims and opens it underneath)
        ly = _math(t, "SUBTRACT", (gin, "Muzzle Start"), 500.0, "lip box centre y")
        lz = _math(t, "ADD", (gin, "Lip Line"), EYE_HEIGHT - 500.0, "lip box centre z")
        lt = _box(t, (ly, 0), (lz, 0))
        # behind Muzzle Start: everything below Jaw Line
        jy = _math(t, "ADD", (gin, "Muzzle Start"), 500.0, "jaw box centre y")
        jz = _math(t, "ADD", (gin, "Jaw Line"), EYE_HEIGHT - 500.0, "jaw box centre z")
        jt = _box(t, (jy, 0), (jz, 0))
        by = _math(t, "ADD", (gin, "Mask Back"), 500.0, "back box centre y")
        bt = _box(t, (by, 0), EYE_HEIGHT)
        straps = _strap_slots(t, gin)
    with gn.stage(t, "6 · Eye cutters, teeth"):
        cut = _collection_blob(t, cuts, vox, 0, 0)
        fangs = _collection_blob(t, teeth, vox, 0, 1)
        tufts = _collection_blob(t, mane, vox, 2, 1)
    with gn.stage(t, "7 · Shell, teeth, mane"):
        shell = _bool(t, "DIFFERENCE", (outer, "Mesh"), (inner, "Mesh"), face,
                      (lt, "Geometry"), (jt, "Geometry"), (bt, "Geometry"), (cut, "Geometry"),
                      (straps, "Geometry"), label="head - cavities")  # fmt: skip
        whole = _bool(t, "UNION", (shell, "Mesh"), (fangs, "Geometry"), (tufts, "Geometry"), label="+ teeth + mane")  # fmt: skip
    with gn.stage(t, "8 · Min wall: trim what an opening by Min Wall / 2 removes"):
        # shrink by r, grow back by r + one voxel and intersect: the exact boolean surfaces
        # survive wherever the shell is thick enough (re-meshing it all left voxel
        # terraces on the big flat cone cuts; a margin under a voxel let them cut grooves);
        # only thinner bits and knife edges go
        fvox = (gin, "Finish Voxel Size")
        r = _math(t, "MULTIPLY", (gin, "Min Wall"), 0.5, "min wall / 2")
        nr = _math(t, "MULTIPLY", (r, 0), -1.0)
        rg = _math(t, "ADD", (r, 0), fvox, "r + one voxel")
        rband = _math(t, "ADD", (_math(t, "DIVIDE", (rg, 0), fvox, "(r + margin) / voxel"), 0), 3.0)  # fmt: skip
        shrunk = _offset_mesh(t, (whole, "Mesh"), fvox, (nr, 0), (rband, 0))
        keep = _offset_mesh(t, (shrunk, "Mesh"), fvox, (rg, 0), (rband, 0))
        trimmed = _bool(t, "INTERSECT", (whole, "Mesh"), (keep, "Mesh"), label="shell within opened + margin")  # fmt: skip
        clean = _drop_fragments(t, (trimmed, "Mesh"))
        # lazy switch: with the pass off, none of this stage is evaluated
        sw = gn.node(t, "GeometryNodeSwitch", "min wall pass?", props={"input_type": "GEOMETRY"})
        gn.link(t, gin, "Min Wall Pass", sw, "Switch")
        gn.link(t, whole, "Mesh", sw, "False")
        gn.link(t, clean, "Geometry", sw, "True")
        smooth = gn.node(t, "GeometryNodeSetShadeSmooth")
        gn.link(t, sw, "Output", smooth, "Geometry")
        gn.link(t, smooth, "Geometry", gout, "Geometry")
    gn.arrange(t)
    gn.prune(t)  # drop inputs no longer declared (renamed/removed knobs)
    return t


# --- display modes and the print bake -----------------------------------------------


def show(mode: str) -> None:
    """What the viewport evaluates and shows:
    head   shape Control curves on Work/Head alone (~1.4 s a step; the mask is off)
    mask   the live Model/Mask (preview params ~3 s, base ~10 s a step)
    print  the baked Print/Mask_Print and Side_<s>/SideHead_<s>_Print; the live mask and
           side heads are off, so nothing heavy evaluates (headless views, export and
           print-pack read these).
    The live side heads (~1 s) show in head and mask modes."""
    head, mask = bpy.data.objects["Head"], bpy.data.objects["Mask"]
    baked = bpy.data.objects.get("Mask_Print")
    if mode not in ("head", "mask", "print"):
        raise ValueError(f"mode {mode!r}: head | mask | print")
    for m in mask.modifiers:
        m.show_viewport = mode == "mask"
    mask.hide_viewport = mode != "mask"
    head.hide_viewport = mode != "head"
    if baked is not None:
        baked.hide_viewport = mode != "print"
    for s in ("L", "R"):
        live = bpy.data.objects.get(f"SideHead_{s}")
        side = bpy.data.objects.get(f"SideHead_{s}_Print")
        if live is not None and side is not None:
            live.hide_viewport = mode == "print"
            side.hide_viewport = mode != "print"


def bake_print() -> bpy.types.Object:
    """Freeze the evaluated Model/Mask (apply base params first) into Print/Mask_Print:
    the print part, and what views render. Coincident boolean vertices are pulled apart and
    the mesh triangulated so the STL stays watertight (`kit.mesh.print_safe`). Re-run after
    any change; mesh data is replaced, the object kept. Leaves the viewport in `print`
    mode."""
    show("mask")
    mask = bpy.data.objects["Mask"]
    bpy.context.view_layer.update()
    data = bpy.data.meshes.new_from_object(mask.evaluated_get(bpy.context.evaluated_depsgraph_get()))  # fmt: skip
    data.name = "Mask_Print"
    obj = bpy.data.objects.get("Mask_Print")
    if obj is None:
        obj = bpy.data.objects.new("Mask_Print", data)
        scene.link(obj, scene.parts())
    else:
        old, obj.data = obj.data, data
        if old.users == 0:
            bpy.data.meshes.remove(old)
    obj.matrix_world = mask.matrix_world
    obj.data.materials.clear()
    for mat in mask.data.materials:
        obj.data.materials.append(mat)
    print(f"bake_print: {mesh.print_safe(obj)}")
    show("print")
    return obj
