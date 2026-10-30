"""Mesh construction and modifier stacks."""

import bmesh
import bpy
from mathutils import Vector

from kit import scene


def from_bmesh(name: str, bm: bmesh.types.BMesh, coll=None) -> bpy.types.Object:
    """Write bm to a new mesh object in coll (default Model). Frees bm."""
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    (coll or scene.model()).objects.link(obj)
    return obj


def box(name: str, size=(1, 1, 1), center=(0, 0, 0), coll=None) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector(c * s + o for c, s, o in zip(v.co, size, center))
    return from_bmesh(name, bm, coll)


def bevel_stack(
    obj: bpy.types.Object,
    width: float = 0.005,
    segments: int = 3,
    angle_deg: float = 30.0,
) -> bpy.types.Object:
    """Hard-surface finish: angle-limited bevel + weighted normals + smooth shading."""
    import math

    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(angle_deg)
    bev.harden_normals = True
    obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL").keep_sharp = True
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def boolean(
    obj: bpy.types.Object, cutter: bpy.types.Object, op: str = "DIFFERENCE"
) -> bpy.types.Modifier:
    """Live boolean; the cutter moves to Work and is hidden from render."""
    mod = obj.modifiers.new(f"Bool_{cutter.name}", "BOOLEAN")
    mod.operation = op
    mod.object = cutter
    scene.link(cutter, scene.work())
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    return mod


def apply_modifiers(obj: bpy.types.Object) -> None:
    """Bake the evaluated mesh into obj and clear its modifier stack."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    old = obj.data
    obj.modifiers.clear()
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def clean(obj: bpy.types.Object, merge: float = 1e-5) -> None:
    """Merge by distance, dissolve degenerates, recalc normals outward."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=merge)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def print_safe(obj: bpy.types.Object, eps: float = 0.01, tol: float = 1e-4) -> dict:
    """Make a boolean result survive export to STL. Mesh Boolean (MANIFOLD) can leave
    distinct vertices at the same position where two sheets touch: manifold in Blender,
    but STL/trimesh merge by position and see edges shared by 4+ faces, and slicers call it
    not watertight. It also leaves sliver n-gons that triangulate into duplicate faces.
    1. collapse connected geometry shorter than tol (zero-length edges, zero-area faces);
    2. move every vertex with an unconnected twin within tol (float32 STL resolves ~3e-5
       at 500) eps inward along its own normal (mesh units: mm in mm files), so each sheet
       backs off into its own solid;
    3. triangulate (BEAUTY), so the exporter's own n-gon fans can't leave slivers;
    4. delete every triangle whose vertex set repeats (a folded sliver triangulates into
       the same triangle twice) and fill the tiny holes that leaves.
    Returns counts, including the edges an STL reader would see shared by more than two
    faces (`stl_bad_edges`, want 0) and Blender's own non-manifold edges (want 0)."""
    from mathutils.kdtree import KDTree

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=tol)
    bm.verts.index_update()
    bm.normal_update()
    kd = KDTree(len(bm.verts))
    for v in bm.verts:
        kd.insert(v.co, v.index)
    kd.balance()
    pinched = [v for v in bm.verts if len(kd.find_range(v.co, tol)) > 1]
    moves = [(v, v.co - v.normal * eps) for v in pinched]
    for v, co in moves:
        v.co = co
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    seen: dict = {}
    for f in bm.faces:
        seen.setdefault(frozenset(f.verts), []).append(f)
    dupes = [f for fs in seen.values() if len(fs) > 1 for f in fs]
    bmesh.ops.delete(bm, geom=dupes, context="FACES")
    edges = [e for e in bm.edges if e.is_boundary]
    bmesh.ops.holes_fill(bm, edges=edges, sides=4)
    # what an STL reader sees: vertices welded by their float32 position
    key = {v: tuple(round(c, 4) for c in v.co) for v in bm.verts}
    uses: dict = {}
    for e in bm.edges:
        k = tuple(sorted((key[e.verts[0]], key[e.verts[1]])))
        uses[k] = uses.get(k, 0) + len(e.link_faces)
    out = {
        "pinched_verts": len(pinched),
        "faces": len(bm.faces),
        "non_manifold": sum(1 for e in bm.edges if not e.is_manifold),
        "stl_bad_edges": sum(1 for n in uses.values() if n != 2),
    }
    bm.to_mesh(obj.data)
    bm.free()
    return out
