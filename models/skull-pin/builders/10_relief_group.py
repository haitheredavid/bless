# GN_SkullPin_Relief: a symmetric half-round relief from a half outline.
#
# Outline: closed curve in x >= 0 whose straight closing segment lies on x = 0 (the mirror
# axis), read in ORIGINAL space. The half is filled, subdivided, and each point stores `d`,
# its distance to the outer outline (the axis segment excluded). The fill is extruded by
# Edge Height (side wall), the top is lifted by Height * (d/dmax)^Edge Power plus a midline
# Ridge, the axis wall is dropped, and the half is mirrored and merged: watertight, flat
# back on z = 0.
from kit import gn

NAME = "GN_SkullPin_Relief"
AXIS_EPS = 1e-3

t = gn.tree(NAME, reset=True)
gn.input(t, "Geometry", "GEOMETRY")
gn.input(t, "Outline", "OBJECT", description="Half outline, x >= 0, closed along x = 0")
gn.input(t, "Height", "FLOAT", 9.0, min=0.5, max=30.0, subtype="DISTANCE",
         description="Relief height above the flat back")  # fmt: skip
gn.input(t, "Edge Height", "FLOAT", 1.2, min=0.0, max=10.0, subtype="DISTANCE",
         description="Straight side wall under the dome")  # fmt: skip
gn.input(t, "Edge Power", "FLOAT", 0.5, min=0.1, max=3.0,
         description="Dome profile: <1 round shoulders, >1 pointed")  # fmt: skip
gn.input(t, "Ridge", "FLOAT", 1.0, min=0.0, max=10.0, subtype="DISTANCE",
         description="Midline crest added on top of the dome")  # fmt: skip
gn.input(t, "Ridge Width", "FLOAT", 4.0, min=0.1, max=30.0, subtype="DISTANCE",
         description="Half width of the midline crest")  # fmt: skip
gn.input(
    t, "Detail", "INT", 3, min=0, max=6, description="Subdivision level of the fill"
)
gn.input(t, "Smooth", "INT", 3, min=0, max=50,
         description="SDF mean-filter iterations (softens creases and the rim)")  # fmt: skip
gn.input(t, "Voxel Size", "FLOAT", 0.15, min=0.05, max=1.0, subtype="DISTANCE",
         description="SDF remesh resolution")  # fmt: skip
gn.input(t, "Cuts", "COLLECTION",
         description="x >= 0 side, mirrored. Closed curves cut down to Cut Floor; open curves "
                     "cut Groove Width slots")  # fmt: skip
gn.input(t, "Cut Floor", "FLOAT", 3.0, min=1.2, max=20.0, subtype="DISTANCE",
         description="Floor height of sockets/cavities above the back (min 1.2 mm skin)")  # fmt: skip
gn.input(t, "Groove Width", "FLOAT", 0.8, min=0.6, max=5.0, subtype="DISTANCE",
         description="Slot width of open Cuts curves (teeth gaps, beak line)")  # fmt: skip
gn.input(t, "Adds", "COLLECTION",
         description="x >= 0 side, mirrored. Open curves become round tubes (radius = curve "
                     "point radius x Add Radius, centre z = object z); clipped at z = 0")  # fmt: skip
gn.input(t, "Add Radius", "FLOAT", 1.0, min=0.0, max=10.0,
         description="Multiplier on the Adds curves' point radii (mm)")  # fmt: skip
# style knobs (neutral defaults); [variants.burton] drives them
gn.input(t, "Socket Scale", "FLOAT", 1.0, min=0.3, max=2.0,
         description="Scale each closed cut about its own centre (big hollow eyes > 1)")  # fmt: skip
gn.input(t, "Cranium Swell", "FLOAT", 1.0, min=0.5, max=2.0,
         description="Widen the back of the skull, fading to 1 at the tip (bulb head > 1)")  # fmt: skip
gn.input(t, "Width Scale", "FLOAT", 1.0, min=0.5, max=1.5,
         description="Overall x scale applied after everything")  # fmt: skip
gn.input(t, "Stitches", "INT", 0, min=0, max=20,
         description="Cross stitches on a midline seam over the cranium (0 = none)")  # fmt: skip
gn.input(t, "Stitch Depth", "FLOAT", 1.0, min=0.3, max=4.0, subtype="DISTANCE",
         description="Seam / stitch slot depth below the crown")  # fmt: skip
# safety-pin channel on the back: a bore along y whose middle is floored (the pin is held
# there) and whose ends are open trenches down through the back, where the pin goes in/out
gn.input(t, "Pin Diameter", "FLOAT", 2.2, min=1.0, max=5.0, subtype="DISTANCE",
         description="Bore / trench width (safety-pin wire + clearance)")  # fmt: skip
gn.input(t, "Pin Length", "FLOAT", 20.0, min=0.0, max=60.0, subtype="DISTANCE",
         description="Total channel length along y (0 = no channel)")  # fmt: skip
gn.input(t, "Pin Z", "FLOAT", 2.4, min=1.5, max=10.0, subtype="DISTANCE",
         description="Bore centre above the back (floor = Pin Z - Pin Diameter / 2)")  # fmt: skip
gn.input(t, "Pin Y", "FLOAT", -12.0, min=-40.0, max=40.0, subtype="DISTANCE",
         description="Channel centre along y (skull-local)")  # fmt: skip
gn.input(t, "Pin Trench", "FLOAT", 6.0, min=1.0, max=20.0, subtype="DISTANCE",
         description="Open trench length at each end of the channel")  # fmt: skip
gn.output(t, "Geometry")
gin, gout = gn.io(t)


def math(op, a, b=None, label=""):
    n = gn.node(t, "ShaderNodeMath", label, props={"operation": op})
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, tuple):
            t.links.new(gn._socket(v[0].outputs, v[1]), n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return (n, 0)


def ln(a, b, b_in):
    t.links.new(gn._socket(a[0].outputs, a[1]), gn._socket(b.inputs, b_in))


with gn.stage(t, "1 · Half fill"):
    info = gn.node(t, "GeometryNodeObjectInfo", "Outline")
    gn.link(t, gin, "Outline", info, "Object")
    fill = gn.node(t, "GeometryNodeFillCurve", Mode="Triangles")
    gn.link(t, info, "Geometry", fill, "Curve")
    sub = gn.node(t, "GeometryNodeSubdivideMesh")
    gn.link(t, fill, "Mesh", sub, "Mesh")
    gn.link(t, gin, "Detail", sub, "Level")

with gn.stage(t, "2 · Edge distance d"):
    edges = gn.node(t, "GeometryNodeCurveToMesh")
    gn.link(t, info, "Geometry", edges, "Curve")
    epos = gn.node(t, "GeometryNodeInputPosition")
    exyz = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, epos, "Position", exyz, "Vector")
    on_axis = math("LESS_THAN", math("ABSOLUTE", (exyz, "X")), AXIS_EPS)
    outer = gn.node(
        t, "GeometryNodeDeleteGeometry", "Drop axis edges", props={"domain": "EDGE"}
    )
    gn.link(t, edges, "Mesh", outer, "Geometry")
    ln(on_axis, outer, "Selection")
    prox = gn.node(t, "GeometryNodeProximity")
    if hasattr(prox, "target_element"):
        prox.target_element = "EDGES"
    else:
        gn._socket(prox.inputs, "Target Element").default_value = "Edges"
    gn.link(
        t, outer, "Geometry", prox, "Target" if "Target" in prox.inputs else "Geometry"
    )
    d = (prox, "Distance")
    store = gn.node(t, "GeometryNodeStoreNamedAttribute", "d",
                    props={"data_type": "FLOAT", "domain": "POINT"}, Name="d")  # fmt: skip
    gn.link(t, sub, "Mesh", store, "Geometry")
    ln(d, store, "Value")
    stat = gn.node(
        t, "GeometryNodeAttributeStatistic", "dmax", props={"domain": "POINT"}
    )
    gn.link(t, sub, "Mesh", stat, "Geometry")
    ln(d, stat, "Attribute")

with gn.stage(t, "3 · Wall + dome"):
    ext = gn.node(
        t, "GeometryNodeExtrudeMesh", Offset=(0.0, 0.0, 1.0), Individual=False
    )
    gn.link(t, store, "Geometry", ext, "Mesh")
    gn.link(t, gin, "Edge Height", ext, "Offset Scale")
    dread = gn.node(
        t, "GeometryNodeInputNamedAttribute", props={"data_type": "FLOAT"}, Name="d"
    )
    u = math(
        "DIVIDE", (dread, "Attribute"), math("MAXIMUM", (stat, "Max"), 1e-6), "d/dmax"
    )
    u = math("MINIMUM", math("MAXIMUM", u, 0.0), 1.0)
    shape = math("POWER", u, (gin, "Edge Power"), "(d/dmax)^p")
    rise = math("SUBTRACT", (gin, "Height"), (gin, "Edge Height"))
    dome = math("MULTIPLY", shape, math("MAXIMUM", rise, 0.0), "dome")
    pos = gn.node(t, "GeometryNodeInputPosition")
    pxyz = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, pos, "Position", pxyz, "Vector")
    rx = math(
        "SUBTRACT",
        1.0,
        math("DIVIDE", math("ABSOLUTE", (pxyz, "X")), (gin, "Ridge Width")),
    )
    rx = math("MAXIMUM", rx, 0.0)
    ridge = math(
        "MULTIPLY",
        math("MULTIPLY", math("MULTIPLY", rx, rx), u),
        (gin, "Ridge"),
        "ridge",
    )
    lift = gn.node(t, "ShaderNodeCombineXYZ")
    ln(math("ADD", dome, ridge), lift, "Z")
    setpos = gn.node(t, "GeometryNodeSetPosition")
    gn.link(t, ext, "Mesh", setpos, "Geometry")
    gn.link(t, ext, "Top", setpos, "Selection")
    gn.link(t, lift, "Vector", setpos, "Offset")
    back = gn.node(t, "GeometryNodeFlipFaces", "Back")
    gn.link(t, sub, "Mesh", back, "Mesh")
    half = gn.node(t, "GeometryNodeJoinGeometry", "Half solid")
    gn.link(t, setpos, "Geometry", half, "Geometry")
    gn.link(t, back, "Mesh", half, "Geometry")

with gn.stage(t, "4 · Mirror"):
    fpos = gn.node(t, "GeometryNodeInputPosition")
    fxyz = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, fpos, "Position", fxyz, "Vector")
    axis_face = math("LESS_THAN", math("ABSOLUTE", (fxyz, "X")), AXIS_EPS)
    open_half = gn.node(
        t, "GeometryNodeDeleteGeometry", "Drop axis wall", props={"domain": "FACE"}
    )
    gn.link(t, half, "Geometry", open_half, "Geometry")
    ln(axis_face, open_half, "Selection")
    mirror = gn.node(t, "GeometryNodeTransform", Scale=(-1.0, 1.0, 1.0))
    gn.link(t, open_half, "Geometry", mirror, "Geometry")
    flip = gn.node(t, "GeometryNodeFlipFaces")
    gn.link(t, mirror, "Geometry", flip, "Mesh")
    both = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, open_half, "Geometry", both, "Geometry")
    gn.link(t, flip, "Mesh", both, "Geometry")
    merge = gn.node(t, "GeometryNodeMergeByDistance", Distance=AXIS_EPS)
    gn.link(t, both, "Geometry", merge, "Geometry")


def control_curves(socket):
    """Curves of a Control collection input in skull-local coordinates. ORIGINAL subtracts
    the collection's instance_offset (set to the skull's x)."""
    info = gn.node(
        t, "GeometryNodeCollectionInfo", props={"transform_space": "ORIGINAL"}
    )
    gn.link(t, gin, socket, info, "Collection")
    real = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, info, "Instances", real, "Geometry")
    return real


def split_cyclic(curves):
    """(closed, open) outputs of a curve set."""
    cyc = gn.node(t, "GeometryNodeInputSplineCyclic")
    sep = gn.node(t, "GeometryNodeSeparateGeometry", props={"domain": "CURVE"})
    gn.link(t, curves, "Geometry", sep, "Geometry")
    gn.link(t, cyc, "Cyclic", sep, "Selection")
    return (sep, "Selection"), (sep, "Inverted")


def mirrored_points(curve_out):
    """Open curves -> points every Voxel Size along them, plus their x-mirror, plus one
    sentinel point far below the bed: an empty SDF grid empties every boolean it meets."""
    res = gn.node(t, "GeometryNodeResampleCurve", Mode="Length")
    ln(curve_out, res, "Curve")
    gn.link(t, gin, "Voxel Size", res, "Length")
    pts = gn.node(t, "GeometryNodeCurveToPoints", props={"mode": "EVALUATED"})
    gn.link(t, res, "Curve", pts, "Curve")
    mir = gn.node(t, "GeometryNodeTransform", Scale=(-1.0, 1.0, 1.0))
    gn.link(t, pts, "Points", mir, "Geometry")
    both = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, pts, "Points", both, "Geometry")
    gn.link(t, mir, "Geometry", both, "Geometry")
    sentinel = gn.node(
        t, "GeometryNodePoints", "Sentinel", Count=1, Position=(0.0, 0.0, -50.0)
    )
    gn.link(t, sentinel, "Points", both, "Geometry")
    return both


def sdf_bool(op, grids, label=""):
    """UNION / INTERSECT read only the multi-input "Grid 2" ("Grid 1" is DIFFERENCE's base)."""
    n = gn.node(t, "GeometryNodeSDFGridBoolean", label, props={"operation": op})
    for g in grids:
        t.links.new(gn._socket(g[0].outputs, g[1]), n.inputs[1])
    return (n, "Grid")


def union(a, b, label=""):
    return sdf_bool("UNION", (a, b), label)


with gn.stage(t, "5 · Cuts: closed → prisms"):
    closed, open_ = split_cyclic(control_curves("Cuts"))
    cfill = gn.node(t, "GeometryNodeFillCurve", Mode="N-gons")
    # Socket Scale: resample to poly, then scale each closed curve about its centroid
    cres = gn.node(t, "GeometryNodeResampleCurve", Mode="Count", Count=48)
    ln(closed, cres, "Curve")
    cpos = gn.node(t, "GeometryNodeInputPosition")
    cof = gn.node(t, "GeometryNodeCurveOfPoint")
    acc_p = gn.node(
        t, "GeometryNodeAccumulateField", props={"data_type": "FLOAT_VECTOR"}
    )
    gn.link(t, cpos, "Position", acc_p, "Value")
    gn.link(t, cof, "Curve Index", acc_p, "Group ID")
    acc_n = gn.node(
        t, "GeometryNodeAccumulateField", props={"data_type": "FLOAT"}, Value=1.0
    )
    gn.link(t, cof, "Curve Index", acc_n, "Group ID")
    centroid = gn.node(t, "ShaderNodeVectorMath", props={"operation": "DIVIDE"})
    gn.link(t, acc_p, "Total", centroid, 0)
    cnt = gn.node(t, "ShaderNodeCombineXYZ")
    for ax in ("X", "Y", "Z"):
        gn.link(t, acc_n, "Total", cnt, ax)
    gn.link(t, cnt, "Vector", centroid, 1)
    rel = gn.node(t, "ShaderNodeVectorMath", props={"operation": "SUBTRACT"})
    gn.link(t, cpos, "Position", rel, 0)
    gn.link(t, centroid, "Vector", rel, 1)
    grow = gn.node(t, "ShaderNodeVectorMath", props={"operation": "SCALE"})
    gn.link(t, rel, "Vector", grow, 0)
    gn.link(t, gin, "Socket Scale", grow, "Scale")
    newpos = gn.node(t, "ShaderNodeVectorMath", props={"operation": "ADD"})
    gn.link(t, centroid, "Vector", newpos, 0)
    gn.link(t, grow, "Vector", newpos, 1)
    cscale = gn.node(t, "GeometryNodeSetPosition", "Socket Scale")
    gn.link(t, cres, "Curve", cscale, "Geometry")
    gn.link(t, newpos, "Vector", cscale, "Position")
    gn.link(t, cscale, "Geometry", cfill, "Curve")
    cext = gn.node(
        t, "GeometryNodeExtrudeMesh", Offset=(0.0, 0.0, 1.0), Individual=False
    )
    gn.link(t, cfill, "Mesh", cext, "Mesh")
    ln(
        math("SUBTRACT", math("ADD", (gin, "Height"), 10.0), (gin, "Cut Floor")),
        cext,
        "Offset Scale",
    )
    cbase = gn.node(t, "GeometryNodeFlipFaces")
    gn.link(t, cfill, "Mesh", cbase, "Mesh")
    cjoin = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, cext, "Mesh", cjoin, "Geometry")
    gn.link(t, cbase, "Mesh", cjoin, "Geometry")
    lift_floor = gn.node(t, "ShaderNodeCombineXYZ")
    gn.link(t, gin, "Cut Floor", lift_floor, "Z")
    cmove = gn.node(t, "GeometryNodeTransform")
    gn.link(t, cjoin, "Geometry", cmove, "Geometry")
    gn.link(t, lift_floor, "Vector", cmove, "Translation")
    cmir = gn.node(t, "GeometryNodeTransform", Scale=(-1.0, 1.0, 1.0))
    gn.link(t, cmove, "Geometry", cmir, "Geometry")
    cflip = gn.node(t, "GeometryNodeFlipFaces")
    gn.link(t, cmir, "Geometry", cflip, "Mesh")
    prisms = gn.node(t, "GeometryNodeJoinGeometry", "Mirrored prisms")
    gn.link(t, cmove, "Geometry", prisms, "Geometry")
    gn.link(t, cflip, "Mesh", prisms, "Geometry")
    psdf = gn.node(t, "GeometryNodeMeshToSDFGrid")
    gn.link(t, prisms, "Geometry", psdf, "Mesh")
    gn.link(t, gin, "Voxel Size", psdf, "Voxel Size")

with gn.stage(t, "6 · Cuts: open → slots"):
    # each slot point becomes a vertical column from Cut Floor to above the top
    gpts = mirrored_points(open_)
    step = math("MULTIPLY", (gin, "Voxel Size"), 2.0, "column step")
    span = math("SUBTRACT", math("ADD", (gin, "Height"), 2.0), (gin, "Cut Floor"))
    count = math("CEIL", math("DIVIDE", span, step), label="column count")
    col_start = gn.node(t, "ShaderNodeCombineXYZ")
    gn.link(t, gin, "Cut Floor", col_start, "Z")
    col_step = gn.node(t, "ShaderNodeCombineXYZ")
    ln(step, col_step, "Z")
    column = gn.node(t, "GeometryNodeMeshLine", props={"mode": "OFFSET"})
    ln(count, column, "Count")
    gn.link(t, col_start, "Vector", column, "Start Location")
    gn.link(t, col_step, "Vector", column, "Offset")
    inst = gn.node(t, "GeometryNodeInstanceOnPoints")
    gn.link(t, gpts, "Geometry", inst, "Points")
    gn.link(t, column, "Mesh", inst, "Instance")
    greal = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, inst, "Instances", greal, "Geometry")
    gcloud = gn.node(t, "GeometryNodeMeshToPoints")
    gn.link(t, greal, "Geometry", gcloud, "Mesh")

with gn.stage(t, "6b · Stitches (midline seam)"):
    # seam + cross stitches over the back of the skull, from 8% to 34% of the outline's length
    obox = gn.node(t, "GeometryNodeBoundBox")
    gn.link(t, info, "Geometry", obox, "Geometry")
    omin = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, obox, "Min", omin, "Vector")
    omax = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, obox, "Max", omax, "Vector")
    olen = math("SUBTRACT", (omax, "Y"), (omin, "Y"))
    ya = math("ADD", (omin, "Y"), math("MULTIPLY", olen, 0.08))
    yb = math("ADD", (omin, "Y"), math("MULTIPLY", olen, 0.34))
    pa = gn.node(t, "ShaderNodeCombineXYZ")
    ln(ya, pa, "Y")
    pb = gn.node(t, "ShaderNodeCombineXYZ")
    ln(yb, pb, "Y")
    rows = gn.node(
        t, "GeometryNodeMeshLine", "Stitch rows", props={"mode": "END_POINTS"}
    )
    gn.link(t, gin, "Stitches", rows, "Count")
    gn.link(t, pa, "Vector", rows, "Start Location")
    gn.link(t, pb, "Vector", rows, "Offset")  # END_POINTS: "Offset" is the end location
    cross = gn.node(t, "GeometryNodeMeshLine", "Cross stitch", props={"mode": "END_POINTS"},
                    Count=24, Start_Location=(-1.6, 0.0, 0.0), Offset=(1.6, 0.0, 0.0))  # fmt: skip
    sinst = gn.node(t, "GeometryNodeInstanceOnPoints")
    gn.link(t, rows, "Mesh", sinst, "Points")
    gn.link(t, cross, "Mesh", sinst, "Instance")
    sreal = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, sinst, "Instances", sreal, "Geometry")
    seam_n = math("MULTIPLY", math("CEIL", math("DIVIDE", math("SUBTRACT", yb, ya), (gin, "Voxel Size"))),
                  math("MINIMUM", (gin, "Stitches"), 1.0), "seam points (0 if no stitches)")  # fmt: skip
    seam = gn.node(t, "GeometryNodeMeshLine", "Seam", props={"mode": "END_POINTS"})
    ln(seam_n, seam, "Count")
    gn.link(t, pa, "Vector", seam, "Start Location")
    gn.link(t, pb, "Vector", seam, "Offset")
    sjoin = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, sreal, "Geometry", sjoin, "Geometry")
    gn.link(t, seam, "Mesh", sjoin, "Geometry")
    crown = math("ADD", (gin, "Height"), (gin, "Ridge"), "crown z")
    sstart = gn.node(t, "ShaderNodeCombineXYZ")
    ln(math("SUBTRACT", crown, (gin, "Stitch Depth")), sstart, "Z")
    scol = gn.node(t, "GeometryNodeMeshLine", props={"mode": "OFFSET"})
    ln(
        math("CEIL", math("DIVIDE", math("ADD", (gin, "Stitch Depth"), 2.0), step)),
        scol,
        "Count",
    )
    gn.link(t, sstart, "Vector", scol, "Start Location")
    gn.link(t, col_step, "Vector", scol, "Offset")
    scinst = gn.node(t, "GeometryNodeInstanceOnPoints")
    gn.link(t, sjoin, "Geometry", scinst, "Points")
    gn.link(t, scol, "Mesh", scinst, "Instance")
    screal = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, scinst, "Instances", screal, "Geometry")
    spts = gn.node(t, "GeometryNodeMeshToPoints")
    gn.link(t, screal, "Geometry", spts, "Mesh")
    slots = gn.node(t, "GeometryNodeJoinGeometry", "Slots + stitches")
    gn.link(t, gcloud, "Points", slots, "Geometry")
    gn.link(t, spts, "Points", slots, "Geometry")
    gsdf = gn.node(t, "GeometryNodePointsToSDFGrid")
    gn.link(t, slots, "Geometry", gsdf, "Points")
    ln(math("MULTIPLY", (gin, "Groove Width"), 0.5), gsdf, "Radius")
    gn.link(t, gin, "Voxel Size", gsdf, "Voxel Size")

with gn.stage(t, "6c · Pin channel"):
    half_len = math("MULTIPLY", (gin, "Pin Length"), 0.5)
    y0 = math("SUBTRACT", (gin, "Pin Y"), half_len)
    y1 = math("ADD", (gin, "Pin Y"), half_len)

    def pin_line(ya_, yb_, label):
        """Points every Voxel Size on x = 0, z = Pin Z, from y = ya_ to yb_."""
        a = gn.node(t, "ShaderNodeCombineXYZ")
        ln(ya_, a, "Y")
        gn.link(t, gin, "Pin Z", a, "Z")
        b = gn.node(t, "ShaderNodeCombineXYZ")
        ln(yb_, b, "Y")
        gn.link(t, gin, "Pin Z", b, "Z")
        line = gn.node(t, "GeometryNodeMeshLine", label, props={"mode": "END_POINTS"})
        n_ = math("ADD", math("CEIL", math("DIVIDE", math("ABSOLUTE", math("SUBTRACT", yb_, ya_)),
                                           (gin, "Voxel Size"))), 1.0)  # fmt: skip
        ln(
            math("MULTIPLY", n_, math("MINIMUM", (gin, "Pin Length"), 1.0)),
            line,
            "Count",
        )
        gn.link(t, a, "Vector", line, "Start Location")
        gn.link(t, b, "Vector", line, "Offset")
        return line

    bore = pin_line(y0, y1, "Bore")
    trench_a = pin_line(y0, math("ADD", y0, (gin, "Pin Trench")), "Trench A")
    trench_b = pin_line(math("SUBTRACT", y1, (gin, "Pin Trench")), y1, "Trench B")
    trenches = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, trench_a, "Mesh", trenches, "Geometry")
    gn.link(t, trench_b, "Mesh", trenches, "Geometry")
    down = gn.node(t, "ShaderNodeCombineXYZ")
    ln(math("MULTIPLY", step, -1.0), down, "Z")
    tcol = gn.node(t, "GeometryNodeMeshLine", props={"mode": "OFFSET"})
    ln(
        math("CEIL", math("DIVIDE", math("ADD", (gin, "Pin Z"), 1.0), step)),
        tcol,
        "Count",
    )
    gn.link(t, down, "Vector", tcol, "Offset")
    tinst = gn.node(t, "GeometryNodeInstanceOnPoints")
    gn.link(t, trenches, "Geometry", tinst, "Points")
    gn.link(t, tcol, "Mesh", tinst, "Instance")
    treal = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, tinst, "Instances", treal, "Geometry")
    pjoin = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, bore, "Mesh", pjoin, "Geometry")
    gn.link(t, treal, "Geometry", pjoin, "Geometry")
    sentinel_p = gn.node(t, "GeometryNodePoints", Count=1, Position=(0.0, 0.0, -50.0))
    ppts = gn.node(t, "GeometryNodeMeshToPoints")
    gn.link(t, pjoin, "Geometry", ppts, "Mesh")
    pall = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, ppts, "Points", pall, "Geometry")
    gn.link(t, sentinel_p, "Points", pall, "Geometry")
    pinsdf = gn.node(t, "GeometryNodePointsToSDFGrid")
    gn.link(t, pall, "Geometry", pinsdf, "Points")
    ln(math("MULTIPLY", (gin, "Pin Diameter"), 0.5), pinsdf, "Radius")
    gn.link(t, gin, "Voxel Size", pinsdf, "Voxel Size")
    cut_grid = sdf_bool("UNION", ((psdf, "SDF Grid"), (gsdf, "SDF Grid"), (pinsdf, "SDF Grid")),
                        "All cuts")  # fmt: skip

with gn.stage(t, "7 · Adds: open → tubes"):
    _, add_open = split_cyclic(control_curves("Adds"))
    apts = mirrored_points(add_open)
    radius = gn.node(t, "GeometryNodeInputRadius")
    asdf = gn.node(t, "GeometryNodePointsToSDFGrid")
    gn.link(t, apts, "Geometry", asdf, "Points")
    ln(math("MULTIPLY", (radius, "Radius"), (gin, "Add Radius")), asdf, "Radius")
    gn.link(t, gin, "Voxel Size", asdf, "Voxel Size")

with gn.stage(t, "8 · Ground box (clip z < 0)"):
    everything = gn.node(t, "GeometryNodeJoinGeometry")
    gn.link(t, merge, "Geometry", everything, "Geometry")
    gn.link(t, apts, "Geometry", everything, "Geometry")
    bbox = gn.node(t, "GeometryNodeBoundBox", Use_Radius=True)
    gn.link(t, everything, "Geometry", bbox, "Geometry")
    pad = 4.0
    bmin = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, bbox, "Min", bmin, "Vector")
    bmax = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, bbox, "Max", bmax, "Vector")
    size = gn.node(t, "ShaderNodeCombineXYZ")
    centre = gn.node(t, "ShaderNodeCombineXYZ")
    for ax in ("X", "Y"):
        ln(math("ADD", math("SUBTRACT", (bmax, ax), (bmin, ax)), pad), size, ax)
        ln(math("MULTIPLY", math("ADD", (bmax, ax), (bmin, ax)), 0.5), centre, ax)
    top = math("ADD", (bmax, "Z"), pad)
    ln(top, size, "Z")
    ln(math("MULTIPLY", top, 0.5), centre, "Z")
    cube = gn.node(t, "GeometryNodeMeshCube")
    gn.link(t, size, "Vector", cube, "Size")
    place = gn.node(t, "GeometryNodeTransform")
    gn.link(t, cube, "Mesh", place, "Geometry")
    gn.link(t, centre, "Vector", place, "Translation")
    box = gn.node(t, "GeometryNodeMeshToSDFGrid")
    gn.link(t, place, "Geometry", box, "Mesh")
    gn.link(t, gin, "Voxel Size", box, "Voxel Size")

with gn.stage(t, "9 · SDF finish"):
    sdf = gn.node(t, "GeometryNodeMeshToSDFGrid")
    gn.link(t, merge, "Geometry", sdf, "Mesh")
    gn.link(t, gin, "Voxel Size", sdf, "Voxel Size")
    body = union((sdf, "SDF Grid"), (asdf, "SDF Grid"), "Body + adds")
    clip = sdf_bool("INTERSECT", (body, (box, "SDF Grid")), "Clip z<0")
    carve = gn.node(
        t, "GeometryNodeSDFGridBoolean", "Carve", props={"operation": "DIFFERENCE"}
    )
    ln(clip, carve, "Grid 1")
    ln(cut_grid, carve, "Grid 2")
    mean = gn.node(t, "GeometryNodeSDFGridMean", Width=1)
    gn.link(t, carve, "Grid", mean, "Grid")
    gn.link(t, gin, "Smooth", mean, "Iterations")
    remesh = gn.node(t, "GeometryNodeGridToMesh", Threshold=0.0)
    gn.link(t, mean, "Grid", remesh, "Grid")

with gn.stage(t, "10 · Style (cranium swell, width)"):
    rbox = gn.node(t, "GeometryNodeBoundBox")
    gn.link(t, remesh, "Mesh", rbox, "Geometry")
    rmin = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, rbox, "Min", rmin, "Vector")
    rmax = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, rbox, "Max", rmax, "Vector")
    spos = gn.node(t, "GeometryNodeInputPosition")
    sxyz = gn.node(t, "ShaderNodeSeparateXYZ")
    gn.link(t, spos, "Position", sxyz, "Vector")
    tt = math("DIVIDE", math("SUBTRACT", (sxyz, "Y"), (rmin, "Y")),
              math("MAXIMUM", math("SUBTRACT", (rmax, "Y"), (rmin, "Y")), 1e-6), "t along y")  # fmt: skip
    back = math("POWER", math("SUBTRACT", 1.0, tt), 2.0, "(1-t)^2")
    swell = math(
        "ADD",
        1.0,
        math("MULTIPLY", math("SUBTRACT", (gin, "Cranium Swell"), 1.0), back),
    )
    sx = math("MULTIPLY", swell, (gin, "Width Scale"), "x scale")
    styled = gn.node(t, "ShaderNodeCombineXYZ")
    ln(math("MULTIPLY", (sxyz, "X"), sx), styled, "X")
    gn.link(t, sxyz, "Y", styled, "Y")
    gn.link(t, sxyz, "Z", styled, "Z")
    restyle = gn.node(t, "GeometryNodeSetPosition")
    gn.link(t, remesh, "Mesh", restyle, "Geometry")
    gn.link(t, styled, "Vector", restyle, "Position")
    finish = gn.node(t, "GeometryNodeSetShadeSmooth")
    gn.link(t, restyle, "Geometry", finish, "Geometry")
    gn.link(t, finish, "Geometry", gout, "Geometry")

gn.arrange(t)
