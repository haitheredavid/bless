"""Viewshed helpers for fenway-viewshed builders (not an NN step: build_all skips it).

Layers (collections under Model), materials, data/ readers (written by `blend context
fetch`) and the GN groups the NN builders attach.

Spaces: Control inputs (Footprint, Path, Source) are read in ORIGINAL space and the host
is parented to its Control object (follow()), so moving the Control in Object mode moves
the result. Ground is read RELATIVE to the host. Control objects aren't rendered, so a
RELATIVE read of one would pin the result to it when `blend views` re-places the model.
"""

import json
import re
import tomllib
from pathlib import Path

import bpy
from kit import gn, materials, scene

DATA = Path(bpy.path.abspath("//data"))
MODES = ("data", "hand", "both")

LAYERS = {  # collection -> parent ("Model" = the Model collection); parents listed first
    "VS_Blockers": "Model",
    "BLK_Terrain_Data": "VS_Blockers",
    "BLK_Terrain_Hand": "VS_Blockers",
    "BLK_Buildings_Data": "VS_Blockers",
    "BLK_Buildings_Hand": "VS_Blockers",
    "BLK_Foliage_Data": "VS_Blockers",
    "BLK_Foliage_Hand": "VS_Blockers",
    "VS_Targets": "Model",
    "TGT_Landmarks": "VS_Targets",
    "VS_Designs": "Model",
    "DSN_OptionA": "VS_Designs",
    "VS_Points": "Model",
    "PTS_Observers": "VS_Points",
    "PTS_TargetSamples": "VS_Points",
    "PTS_Custom": "VS_Points",
}
COLOURS = {
    "VS_Building": "#D9D6CF",
    "VS_Foliage": "#5F7F4F",
    "VS_Target": "#D64541",
    "VS_Design": "#3B7DD8",
    "VS_Points": "#F2C14E",
    "VS_Terrain": "#9A9A8A",
}


# --- config and data --------------------------------------------------------------


def site() -> dict:
    with open(bpy.path.abspath("//model.toml"), "rb") as f:
        return tomllib.load(f).get("site", {})


def mode() -> str:
    m = site().get("context", "data")
    if m not in MODES:
        raise ValueError("[site] context must be data, hand or both")
    return m


def wants_data() -> bool:
    return mode() in ("data", "both")


def wants_hand() -> bool:
    return mode() in ("hand", "both")


def data(name: str) -> dict | list | None:
    path = DATA / name
    return json.loads(path.read_text()) if path.exists() else None


# --- scene --------------------------------------------------------------------------


def layer(name: str) -> bpy.types.Collection:
    parent = LAYERS[name]
    return scene.collection(name, scene.model() if parent == "Model" else layer(parent))


def ground() -> bpy.types.Object | None:
    return bpy.data.objects.get("CTX_Terrain") or bpy.data.objects.get(
        "CTX_Ground_Hand"
    )


def mat(name: str) -> bpy.types.Material:
    """Created once: hand-picked colours survive rebuilds."""
    m = bpy.data.materials.get(name) or materials.principled(name, COLOURS[name])
    if name == "VS_Terrain":
        _ortho(m)
    return m


def _ortho(m: bpy.types.Material) -> None:
    path = DATA / "ortho.jpg"
    nodes = m.node_tree.nodes
    if not path.exists() or any(n.type == "TEX_IMAGE" for n in nodes):
        return
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    tex.image.filepath = "//data/ortho.jpg"
    tex.location = (-400, 200)
    m.node_tree.links.new(tex.outputs["Color"], materials.bsdf(m).inputs["Base Color"])


def follow(host: bpy.types.Object, ctl: bpy.types.Object) -> bpy.types.Object:
    """Parent host to Control object ctl with an identity local transform."""
    host.parent = ctl
    host.matrix_parent_inverse.identity()
    host.matrix_basis.identity()
    return host


def mesh_object(name: str, verts, faces, coll) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    obj = bpy.data.objects.new(name, me)
    coll.objects.link(obj)
    return obj


def point_attrs(obj: bpy.types.Object, attrs: dict) -> None:
    for key, values in attrs.items():
        if key in obj.data.attributes:
            continue
        a = obj.data.attributes.new(key, "FLOAT", "POINT")
        a.data.foreach_set("value", [float(v) for v in values])


# --- node helpers -------------------------------------------------------------------


def menu(n, socket: str, want: str) -> None:
    """Set a menu socket by item name, matched case-insensitively against the items the
    node reports (menu items aren't in bl_rna, so read them from its TypeError)."""
    sock = n.inputs[socket]
    try:
        sock.default_value = want
        return
    except TypeError as e:
        items = re.findall(r"'([^']+)'", str(e).split("not found in", 1)[-1])
    match = next((i for i in items if i.lower() == want.lower()), None)
    if match is None:
        raise ValueError(f"{n.bl_idname}.{socket}: {want!r} not in {items}")
    sock.default_value = match


def enum(n, prop: str, want: str) -> None:
    """Set a node enum property after checking the identifier exists in bl_rna."""
    items = [e.identifier for e in n.bl_rna.properties[prop].enum_items]
    if want not in items:
        raise ValueError(f"{n.bl_idname}.{prop}: {want!r} not in {items}")
    setattr(n, prop, want)


def _info(t, gin, socket: str, space: str = "ORIGINAL"):
    """Object Info on group input `socket`."""
    info = gn.node(t, "GeometryNodeObjectInfo", socket)
    enum(info, "transform_space", space)
    gn.link(t, gin, socket, info, "Object")
    return info


def _down_raycast(t, target_geometry_node):
    """Raycast down onto target from 1000 m above each evaluated position."""
    pos = gn.node(t, "GeometryNodeInputPosition")
    up = gn.node(t, "ShaderNodeVectorMath", props={"operation": "ADD"})
    up.inputs[1].default_value = (0, 0, 1000)
    ray = gn.node(t, "GeometryNodeRaycast", Ray_Direction=(0, 0, -1), Ray_Length=5000)
    enum(ray, "data_type", "FLOAT")
    gn.link(t, pos, "Position", up, 0)
    gn.link(t, up, "Vector", ray, "Source Position")
    gn.link(t, target_geometry_node, "Geometry", ray, "Target Geometry")
    return ray, pos


def _math(t, op: str, a=None, b=None):
    n = gn.node(t, "ShaderNodeMath", props={"operation": op})
    for i, v in enumerate((a, b)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], n, i)
        elif v is not None:
            n.inputs[i].default_value = v
    return n


def _z(t, src=None, x=0.0, y=0.0):
    """CombineXYZ (x, y, src) where src is (node, socket)."""
    c = gn.node(t, "ShaderNodeCombineXYZ", X=x, Y=y)
    if src:
        gn.link(t, src[0], src[1], c, "Z")
    return c


def _switch(t, kind: str, sel, false, true):
    s = gn.node(t, "GeometryNodeSwitch")
    enum(s, "input_type", kind)
    gn.link(t, sel[0], sel[1], s, "Switch")
    for name, v in (("False", false), ("True", true)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], s, name)
        elif v is not None:
            s.inputs[name].default_value = v
    return s


def _material(t, gin, src, src_out: str, gout) -> None:
    sm = gn.node(t, "GeometryNodeSetMaterial")
    gn.link(t, src, src_out, sm, "Geometry")
    gn.link(t, gin, "Material", sm, "Material")
    gn.link(t, sm, "Geometry", gout, "Geometry")


def _start(name: str):
    t = gn.tree(name)
    if gn.current(t, __file__):
        return t, False
    return gn.tree(name, reset=True), True


def _finish(t):
    gn.arrange(t)
    gn.stamp(t, __file__)
    return t


# --- GN groups ----------------------------------------------------------------------


def massing():
    """GN_FenwayViewshed_Massing: Footprint curve (flattened) filled and extruded from the
    lowest ground hit under it minus Sink, to Height above that ground."""
    t, build = _start("GN_FenwayViewshed_Massing")
    if not build:
        return t
    gn.input(t, "Geometry", "GEOMETRY")
    gn.input(
        t, "Footprint", "OBJECT", description="Closed curve; moves with the object"
    )
    gn.input(t, "Ground", "OBJECT", description="Terrain to sit on")
    gn.input(t, "Height", "FLOAT", 45.0, min=0.0, subtype="DISTANCE")
    gn.input(t, "Sink", "FLOAT", 1.0, min=0.0, subtype="DISTANCE")
    gn.input(t, "Material", "MATERIAL")
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    with gn.stage(t, "1 · Footprint, flat"):
        info = _info(t, gin, "Footprint")
        pos = gn.node(t, "GeometryNodeInputPosition")
        sep = gn.node(t, "ShaderNodeSeparateXYZ")
        flat = gn.node(t, "ShaderNodeCombineXYZ")
        setz = gn.node(t, "GeometryNodeSetPosition")
        fill = gn.node(t, "GeometryNodeFillCurve")
        menu(fill, "Mode", "N-gons")  # triangles extrude inner walls
        gn.link(t, pos, "Position", sep, "Vector")
        gn.link(t, sep, "X", flat, "X")
        gn.link(t, sep, "Y", flat, "Y")
        gn.link(t, info, "Geometry", setz, "Geometry")
        gn.link(t, flat, "Vector", setz, "Position")
        gn.link(t, setz, "Geometry", fill, "Curve")
    with gn.stage(t, "2 · Lowest ground hit"):
        gnd = _info(t, gin, "Ground", "RELATIVE")
        ray, _ = _down_raycast(t, gnd)
        hit = gn.node(t, "ShaderNodeSeparateXYZ")
        stat = gn.node(t, "GeometryNodeAttributeStatistic")
        enum(stat, "domain", "POINT")
        enum(stat, "data_type", "FLOAT")
        gn.link(t, ray, "Hit Position", hit, "Vector")
        gn.link(t, fill, "Mesh", stat, "Geometry")
        gn.link(t, ray, "Is Hit", stat, "Selection")
        gn.link(t, hit, "Z", stat, "Attribute")
    with gn.stage(t, "3 · Drop to ground − Sink"):
        base_z = _math(t, "SUBTRACT", (stat, "Min"), (gin, "Sink"))
        drop = gn.node(t, "GeometryNodeSetPosition")
        gn.link(t, fill, "Mesh", drop, "Geometry")
        gn.link(t, _z(t, (base_z, "Value")), "Vector", drop, "Offset")
    with gn.stage(t, "4 · Extrude Height + Sink"):
        rise = _math(t, "ADD", (gin, "Height"), (gin, "Sink"))
        ext = gn.node(t, "GeometryNodeExtrudeMesh", Offset=(0, 0, 1), Individual=False)
        gn.link(t, drop, "Geometry", ext, "Mesh")
        gn.link(t, rise, "Value", ext, "Offset Scale")
    with gn.stage(t, "5 · Close base, material"):
        base = gn.node(t, "GeometryNodeFlipFaces")
        join = gn.node(t, "GeometryNodeJoinGeometry")
        merge = gn.node(t, "GeometryNodeMergeByDistance", Distance=1e-3)
        gn.link(t, drop, "Geometry", base, "Mesh")
        gn.link(t, ext, "Mesh", join, "Geometry")
        gn.link(t, base, "Mesh", join, "Geometry")
        gn.link(t, join, "Geometry", merge, "Geometry")
        _material(t, gin, merge, "Geometry", gout)
    return _finish(t)


def trees():
    """GN_FenwayViewshed_Trees: points (own + Source) snapped to Ground, each an ico-sphere
    crown of radius crown_r × Crown Scale topping out at tree_h, on a thin trunk."""
    t, build = _start("GN_FenwayViewshed_Trees")
    if not build:
        return t
    gn.input(t, "Geometry", "GEOMETRY")
    gn.input(t, "Source", "OBJECT", description="Extra tree points (mesh vertices)")
    gn.input(t, "Ground", "OBJECT", description="Terrain to sit on")
    gn.input(t, "Crown Scale", "FLOAT", 1.0, min=0.0)
    gn.input(t, "Default Height", "FLOAT", 12.0, min=0.0, subtype="DISTANCE")
    gn.input(t, "Default Crown Radius", "FLOAT", 4.0, min=0.0, subtype="DISTANCE")
    gn.input(t, "Trunk Radius", "FLOAT", 0.2, min=0.0, subtype="DISTANCE")
    gn.input(t, "Material", "MATERIAL")
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    with gn.stage(t, "1 · Tree points"):
        src = _info(t, gin, "Source")
        join = gn.node(t, "GeometryNodeJoinGeometry")
        pts = gn.node(t, "GeometryNodeMeshToPoints")
        gn.link(t, gin, "Geometry", join, "Geometry")
        gn.link(t, src, "Geometry", join, "Geometry")
        gn.link(t, join, "Geometry", pts, "Mesh")
    with gn.stage(t, "2 · Snap to ground"):
        gnd = _info(t, gin, "Ground", "RELATIVE")
        ray, _ = _down_raycast(t, gnd)
        snap = gn.node(t, "GeometryNodeSetPosition")
        gn.link(t, pts, "Points", snap, "Geometry")
        gn.link(t, ray, "Is Hit", snap, "Selection")
        gn.link(t, ray, "Hit Position", snap, "Position")
    with gn.stage(t, "3 · Height and crown"):
        attrs = {}
        for key, default in (
            ("tree_h", "Default Height"),
            ("crown_r", "Default Crown Radius"),
        ):
            na = gn.node(t, "GeometryNodeInputNamedAttribute", Name=key)
            enum(na, "data_type", "FLOAT")
            sw = _switch(t, "FLOAT", (na, "Exists"), None, (na, "Attribute"))
            gn.link(t, gin, default, sw, "False")
            attrs[key] = sw
        r = _math(t, "MULTIPLY", (attrs["crown_r"], "Output"), (gin, "Crown Scale"))
        hr = _math(t, "SUBTRACT", (attrs["tree_h"], "Output"), (r, "Value"))
    with gn.stage(t, "4 · Crowns"):
        lift = gn.node(t, "GeometryNodeSetPosition")
        ico = gn.node(t, "GeometryNodeMeshIcoSphere", Radius=1.0, Subdivisions=2)
        crowns = gn.node(t, "GeometryNodeInstanceOnPoints")
        gn.link(t, snap, "Geometry", lift, "Geometry")
        gn.link(t, _z(t, (hr, "Value")), "Vector", lift, "Offset")
        gn.link(t, lift, "Geometry", crowns, "Points")
        gn.link(t, ico, "Mesh", crowns, "Instance")
        gn.link(t, r, "Value", crowns, "Scale")
    with gn.stage(t, "5 · Trunks"):
        cyl = gn.node(t, "GeometryNodeMeshCylinder", Vertices=6, Depth=1.0)
        up = gn.node(t, "GeometryNodeTransform", Translation=(0, 0, 0.5))
        trunks = gn.node(t, "GeometryNodeInstanceOnPoints")
        gn.link(t, gin, "Trunk Radius", cyl, "Radius")
        gn.link(t, cyl, "Mesh", up, "Geometry")
        gn.link(t, snap, "Geometry", trunks, "Points")
        gn.link(t, up, "Geometry", trunks, "Instance")
        gn.link(t, _z(t, (hr, "Value"), x=1.0, y=1.0), "Vector", trunks, "Scale")
    with gn.stage(t, "6 · Realize, material"):
        out = gn.node(t, "GeometryNodeJoinGeometry")
        real = gn.node(t, "GeometryNodeRealizeInstances")
        gn.link(t, crowns, "Instances", out, "Geometry")
        gn.link(t, trunks, "Instances", out, "Geometry")
        gn.link(t, out, "Geometry", real, "Geometry")
        _material(t, gin, real, "Geometry", gout)
    return _finish(t)


def observers():
    """GN_FenwayViewshed_Observers: eye points every Observer Spacing along Path, on Ground."""
    t, build = _start("GN_FenwayViewshed_Observers")
    if not build:
        return t
    gn.input(t, "Geometry", "GEOMETRY")
    gn.input(t, "Path", "OBJECT", description="Observer route (curve)")
    gn.input(t, "Ground", "OBJECT", description="Terrain to stand on")
    gn.input(t, "Observer Spacing", "FLOAT", 10.0, min=1.0, subtype="DISTANCE")
    gn.input(t, "Eye Height", "FLOAT", 1.6, min=0.0, subtype="DISTANCE")
    gn.input(t, "Point Radius", "FLOAT", 0.6, min=0.0, subtype="DISTANCE")
    gn.input(t, "Material", "MATERIAL")
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    with gn.stage(t, "1 · Resample path"):
        path = _info(t, gin, "Path")
        res = gn.node(t, "GeometryNodeResampleCurve")
        menu(res, "Mode", "Length")
        pts = gn.node(t, "GeometryNodeCurveToPoints")
        enum(pts, "mode", "EVALUATED")
        gn.link(t, path, "Geometry", res, "Curve")
        gn.link(t, gin, "Observer Spacing", res, "Length")
        gn.link(t, res, "Curve", pts, "Curve")
    with gn.stage(t, "2 · Ground + eye height"):
        gnd = _info(t, gin, "Ground", "RELATIVE")
        ray, pos = _down_raycast(t, gnd)
        sw = _switch(
            t, "VECTOR", (ray, "Is Hit"), (pos, "Position"), (ray, "Hit Position")
        )
        snap = gn.node(t, "GeometryNodeSetPosition")
        eye = gn.node(t, "GeometryNodeSetPosition")
        gn.link(t, pts, "Points", snap, "Geometry")
        gn.link(t, sw, "Output", snap, "Position")
        gn.link(t, snap, "Geometry", eye, "Geometry")
        gn.link(t, _z(t, (gin, "Eye Height")), "Vector", eye, "Offset")
    with gn.stage(t, "3 · Display"):
        rad = gn.node(t, "GeometryNodeSetPointRadius")
        gn.link(t, eye, "Geometry", rad, "Points")
        gn.link(t, gin, "Point Radius", rad, "Radius")
        _material(t, gin, rad, "Points", gout)
    return _finish(t)


def target_samples():
    """GN_FenwayViewshed_TargetSamples: random points on the Targets collection's surfaces (host at origin),
    nudged out along the normal so later raycasts don't self-hit."""
    t, build = _start("GN_FenwayViewshed_TargetSamples")
    if not build:
        return t
    gn.input(t, "Geometry", "GEOMETRY")
    gn.input(t, "Targets", "COLLECTION")
    gn.input(t, "Target Sample Density", "FLOAT", 0.25, min=0.0)
    gn.input(t, "Seed", "INT", 0)
    gn.input(t, "Sample Offset", "FLOAT", 0.05, min=0.0, subtype="DISTANCE")
    gn.input(t, "Point Radius", "FLOAT", 0.6, min=0.0, subtype="DISTANCE")
    gn.input(t, "Material", "MATERIAL")
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    with gn.stage(t, "1 · Target surfaces"):
        coll = gn.node(t, "GeometryNodeCollectionInfo", Separate_Children=False)
        # ORIGINAL, not RELATIVE: Blender 5.2 crashes (SIGBUS in Distribute) re-evaluating
        # RELATIVE after the targets move (blend views reparents them). Same result while
        # SMP_Targets sits at the origin; studio renders place the samples off-model.
        enum(coll, "transform_space", "ORIGINAL")
        real = gn.node(t, "GeometryNodeRealizeInstances")
        gn.link(t, gin, "Targets", coll, "Collection")
        gn.link(t, coll, "Instances", real, "Geometry")
    with gn.stage(t, "2 · Distribute + offset"):
        dist = gn.node(t, "GeometryNodeDistributePointsOnFaces")
        enum(dist, "distribute_method", "RANDOM")
        nudge = gn.node(t, "ShaderNodeVectorMath", props={"operation": "SCALE"})
        off = gn.node(t, "GeometryNodeSetPosition")
        gn.link(t, real, "Geometry", dist, "Mesh")
        gn.link(t, gin, "Target Sample Density", dist, "Density")
        gn.link(t, gin, "Seed", dist, "Seed")
        gn.link(t, dist, "Normal", nudge, 0)
        gn.link(t, gin, "Sample Offset", nudge, "Scale")
        gn.link(t, dist, "Points", off, "Geometry")
        gn.link(t, nudge, "Vector", off, "Offset")
    with gn.stage(t, "3 · Display"):
        rad = gn.node(t, "GeometryNodeSetPointRadius")
        gn.link(t, off, "Geometry", rad, "Points")
        gn.link(t, gin, "Point Radius", rad, "Radius")
        _material(t, gin, rad, "Points", gout)
    return _finish(t)


def point_display():
    """GN_FenwayViewshed_PointDisplay: a vertex-only mesh shown as points."""
    t, build = _start("GN_FenwayViewshed_PointDisplay")
    if not build:
        return t
    gn.input(t, "Geometry", "GEOMETRY")
    gn.input(t, "Point Radius", "FLOAT", 0.6, min=0.0, subtype="DISTANCE")
    gn.input(t, "Material", "MATERIAL")
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    with gn.stage(t, "1 · Points"):
        pts = gn.node(t, "GeometryNodeMeshToPoints")
        gn.link(t, gin, "Geometry", pts, "Mesh")
        gn.link(t, gin, "Point Radius", pts, "Radius")
        _material(t, gin, pts, "Points", gout)
    return _finish(t)
