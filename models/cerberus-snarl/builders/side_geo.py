"""Side heads for cerberus-snarl: two small heads glued to the mask's side lobes.

The head is the centre head's own Control blobs (CTL_Head + CTL_Mane, CTL_Teeth, minus
CTL_Cuts) without the wearer features: no sight cones, no face cavity, no shell. It is a
solid the slicer fills sparsely, scaled down by Side Scale and posed by a Control empty,
so reshaping the centre head reshapes both.

Modes (GN_Snarl_SideHead):
  Head Only (base)  posed by CTL_MountPose_<s> against the mask's upper side lobe, the
                    back of the skull cut at Mount Back, then the mask (Work/Head solid
                    and the printed Print/Mask_Print) carved out of it: the back becomes
                    a saddle that fits the lobe, glued on (epoxy).
  necked            a swan neck (CTL_Neck_<s>) on a clip plate with two strap slots,
                    posed by CTL_SidePose_<s> over the shoulder ([variants.necked]).
  Pauldron          sunk over the shoulder cap by CTL_PauldronPose_<s>, the shoulder
                    carved out of its underside ([variants.pauldron]).

Frames: a side host (Model/SideHead_L/R) carries the modifier; in necked mode its local
z=0 is the plate's underside. The pose empties mark the head's pupil midpoint and
orientation (the centre head's pupils are at z=EYE_HEIGHT). Controls are read RELATIVE
to the host, so moving the host carries nothing with it: move the Control objects.
"""

import math

import bpy
from head_geo import EYE_HEIGHT, _bool, _drop_fragments, _math, _offset_mesh
from kit import control, gn, mesh, scene

# Default poses (world mm). Wearer looks -Y, so the wearer's left is +X. Pose = pupil
# midpoint + XYZ Euler degrees (nose is -Y: -X pitch lifts it, +Z yaw turns it toward
# +X).
# mount: on the side lobe at pupil height, its glue saddle (which runs ~45 mm up from the
#   aim point) topping out 6 mm under the temple strap slot (z 467.5). Mocked at 30 above
#   the pupils, the user asked 12 lower, but there the saddle still glued over the slot's
#   lower half; forward of it the head cut the eye-level outward sight (45 -> 43 deg).
#   Aimed at (+-95, -8, 422), turned 70 deg out, level, the back face sunk 5 mm under the
#   lobe surface so the carve leaves a full saddle, not a flat with glue gaps (2026-10-31).
# pose (necked): the plate sits on the shoulder top (HeadProxy: z ~240 at |x| 140, ~220 at
#   |x| 188), tilted with its slope. Left rears up and out; right lunges low and forward.
#   Necks are swan arches (x, y, z, radius): up and back from the plate, then forward into
#   the skull underside (head frame (0, 60, -20) at Side Scale 0.5).
# fmt: off
SIDES = {
    "L": {"host": ((150.0, 85.0, 236.0), (0.0, 20.0, 0.0)),
          "mount": ((122.9, -18.2, 422.0), (0.0, 0.0, 70.0)),
          "pose": ((205.0, 40.0, 385.0), (-20.0, 0.0, 30.0)),
          "neck": [(150.0, 85.0, 240.0, 26.0), (162.0, 105.0, 290.0, 21.0), (185.0, 85.0, 335.0, 19.0), (192.6, 61.5, 365.3, 21.0)],
          "pauldron": ((200.0, 50.0, 205.0), (-20.0, 0.0, 85.0))},
    "R": {"host": ((-150.0, 85.0, 236.0), (0.0, -20.0, 0.0)),
          "mount": ((-122.9, -18.2, 422.0), (0.0, 0.0, -70.0)),
          "pose": ((-205.0, -15.0, 335.0), (12.0, 0.0, -30.0)),
          "neck": [(-150.0, 85.0, 240.0, 26.0), (-168.0, 95.0, 280.0, 21.0), (-192.0, 55.0, 305.0, 19.0), (-189.3, 12.2, 331.5, 21.0)],
          "pauldron": ((-195.0, 20.0, 195.0), (15.0, 0.0, -65.0))},
}
# fmt: on


def _pose_empty(name, coll, loc_rot):
    obj = bpy.data.objects.get(name)
    if obj is None:
        obj = control.empty(name, loc_rot[0], size=30.0)
        obj.empty_display_type = "ARROWS"
        obj.rotation_euler = [math.radians(a) for a in loc_rot[1]]
        scene.link(obj, coll)
    return obj


def side_controls() -> dict[str, tuple[bpy.types.Object, ...]]:
    """Control/CTL_Side, per side and created if missing: CTL_MountPose_<s> (empty, the
    head glued to the mask), CTL_SidePose_<s> (empty, the necked head), CTL_Neck_<s>
    (Bezier blob curve) and CTL_PauldronPose_<s> (empty, the head resting on the
    shoulder)."""
    coll = scene.collection("CTL_Side", scene.control())
    out = {}
    for s, d in SIDES.items():
        mount = _pose_empty(f"CTL_MountPose_{s}", coll, d["mount"])
        pose = _pose_empty(f"CTL_SidePose_{s}", coll, d["pose"])
        neck = bpy.data.objects.get(f"CTL_Neck_{s}")
        if neck is None:
            neck = control.curve(f"CTL_Neck_{s}", [p[:3] for p in d["neck"]], closed=False, kind="BEZIER")  # fmt: skip
            for bp, p in zip(neck.data.splines[0].bezier_points, d["neck"]):
                bp.radius = p[3]
            neck.data.bevel_depth = 0
            scene.link(neck, coll)
        paul = _pose_empty(f"CTL_PauldronPose_{s}", coll, d["pauldron"])
        out[s] = (mount, pose, neck, paul)
    return out


def _posed(t, coll, gin, pose):
    """Collection curves (world, head frame at z=EYE_HEIGHT) moved to the pupil origin,
    scaled by Side Scale (radius too) and placed by the pose empty's transform."""
    ci = gn.node(t, "GeometryNodeCollectionInfo", coll.name, props={"transform_space": "ORIGINAL"})  # fmt: skip
    ci.inputs["Collection"].default_value = coll
    real = gn.node(t, "GeometryNodeRealizeInstances")
    gn.link(t, ci, "Instances", real, "Geometry")
    sc = gn.node(t, "ShaderNodeCombineXYZ")
    for k in "XYZ":
        gn.link(t, gin, "Side Scale", sc, k)
    shift = _math(t, "MULTIPLY", (gin, "Side Scale"), -EYE_HEIGHT, "pupils to origin")
    off = gn.node(t, "ShaderNodeCombineXYZ")
    gn.link(t, shift, 0, off, "Z")
    tr = gn.node(t, "GeometryNodeTransform", "scale about the pupils")
    gn.link(t, real, "Geometry", tr, "Geometry")
    gn.link(t, sc, "Vector", tr, "Scale")
    gn.link(t, off, "Vector", tr, "Translation")
    rad = gn.node(t, "GeometryNodeInputRadius")
    r = _math(t, "MULTIPLY", (rad, "Radius"), (gin, "Side Scale"), "radius * scale")
    setr = gn.node(t, "GeometryNodeSetCurveRadius")
    gn.link(t, tr, "Geometry", setr, "Curve")
    gn.link(t, r, 0, setr, "Radius")
    place = gn.node(t, "GeometryNodeTransform", "place by pose")
    place.inputs["Mode"].default_value = "Matrix"
    gn.link(t, setr, "Curve", place, "Geometry")
    gn.link(t, pose, "Transform", place, "Transform")
    return place


def _cube(t, size, center):
    """A cube mesh: size and center are (node, socket) pairs."""
    cube = gn.node(t, "GeometryNodeMeshCube")
    gn.link(t, size[0], size[1], cube, "Size")
    tr = gn.node(t, "GeometryNodeTransform")
    gn.link(t, cube, "Mesh", tr, "Geometry")
    gn.link(t, center[0], center[1], tr, "Translation")
    return tr


def _xyz(t, x, y, z, label=""):
    n = gn.node(t, "ShaderNodeCombineXYZ", label)
    for k, v in zip("XYZ", (x, y, z)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], n, k)
        else:
            n.inputs[k].default_value = v
    return n


def _switch(t, kind, flag, false, true, label=""):
    """Switch node: flag, false and true are (node, socket) pairs."""
    n = gn.node(t, "GeometryNodeSwitch", label, props={"input_type": kind})
    gn.link(t, flag[0], flag[1], n, "Switch")
    gn.link(t, false[0], false[1], n, "False")
    gn.link(t, true[0], true[1], n, "True")
    return n


def side_group(head, cuts, teeth, mane) -> bpy.types.GeometryNodeTree:
    """GN_Snarl_SideHead: posed head blobs + neck blended into one solid, teeth unioned,
    cutters subtracted, cut edges rounded. Head Only (base): no neck or plate; posed by
    Mount Pose, the back of the skull cut at Mount Back (head frame, before Side Scale),
    then Mount Solid (Work/Head) and Mount Shell (Print/Mask_Print) carved out, so the back
    is a saddle that fits the mask. Necked: the clip plate with two strap slots unioned
    and everything below the plate's underside (z=0) cut off. Pauldron: no neck or plate;
    the head sits on the shoulder (Pauldron Pose) and the Shoulder mesh, grown by
    Shoulder Clear, is carved out of its underside like armour."""
    t = gn.tree("GN_Snarl_SideHead", reset=True)
    gn.input(t, "Pose", "OBJECT", description="Empty at the necked head's pupil midpoint; its rotation poses the head")  # fmt: skip
    gn.input(t, "Neck", "OBJECT", description="Neck blob curve (radius = thickness) from the plate into the skull")  # fmt: skip
    gn.input(t, "Head Only", "BOOL", True, description="Just the head, glued to the mask: no neck or clip plate")  # fmt: skip
    gn.input(t, "Mount Pose", "OBJECT", description="Empty posing the head against the mask when Head Only is on")  # fmt: skip
    gn.input(t, "Mount Solid", "OBJECT", description="The mask's solid (Work/Head), carved out of the head's back")  # fmt: skip
    gn.input(t, "Mount Shell", "OBJECT", description="The printed mask (Print/Mask_Print): its mane and teeth carved out too")  # fmt: skip
    gn.input(t, "Mount Back", "FLOAT", 95.0, min=0.0, max=140.0, description="Back-of-skull cut behind the pupils, head-frame mm before Side Scale")  # fmt: skip
    gn.input(t, "Pauldron", "BOOL", False, description="Head resting on the shoulder like armour instead of on a neck and clip plate")  # fmt: skip
    gn.input(t, "Pauldron Pose", "OBJECT", description="Empty posing the head when Pauldron is on")  # fmt: skip
    gn.input(t, "Shoulder", "OBJECT", description="Body mesh carved out of the pauldron's underside (HeadProxy)")  # fmt: skip
    gn.input(t, "Shoulder Clear", "FLOAT", 3.0, min=0.0, max=20.0, description="Gap between the pauldron and the shoulder (padding), mm")  # fmt: skip
    gn.input(t, "Shoulder Voxel Size", "FLOAT", 2.0, min=0.5, max=5.0, description="SDF resolution of the shoulder carve, mm")  # fmt: skip
    gn.input(t, "Side Scale", "FLOAT", 0.35, min=0.3, max=1.0, description="Side head size relative to the centre head")  # fmt: skip
    gn.input(t, "Side Voxel Size", "FLOAT", 1.2, min=0.4, max=4.0, description="SDF resolution of the side head, mm")  # fmt: skip
    gn.input(t, "Side Fillet", "INT", 8, min=0, max=40, description="Fillet iterations where head parts and neck meet")  # fmt: skip
    gn.input(t, "Side Smooth", "INT", 2, min=0, max=10, description="Mean-filter iterations of the blend and of the cut edges")  # fmt: skip
    gn.input(t, "Plate Width", "FLOAT", 60.0, min=30.0, max=150.0, description="Clip plate across the strap (local X), mm")  # fmt: skip
    gn.input(t, "Plate Length", "FLOAT", 100.0, min=40.0, max=200.0, description="Clip plate along the strap (local Y), mm")  # fmt: skip
    gn.input(t, "Plate Thickness", "FLOAT", 5.0, min=2.0, max=15.0, description="Clip plate thickness, mm")  # fmt: skip
    gn.input(t, "Clip Strap Width", "FLOAT", 25.0, min=10.0, max=50.0, description="Strap the plate threads onto, mm")  # fmt: skip
    gn.input(t, "Clip Strap Gap", "FLOAT", 4.0, min=1.5, max=10.0, description="Slot width (strap thickness + clearance), mm")  # fmt: skip
    gn.input(t, "Clip Bridge", "FLOAT", 8.0, min=3.0, max=30.0, description="Plate between each slot and the plate's end, mm")  # fmt: skip
    gn.output(t, "Geometry")
    gin, gout = gn.io(t)
    vox = (gin, "Side Voxel Size")
    with gn.stage(t, "1 · Pose the centre head's blobs"):
        head_pose = _switch(t, "OBJECT", (gin, "Head Only"), (gin, "Pose"), (gin, "Mount Pose"), "necked | mounted pose")  # fmt: skip
        pose_in = _switch(t, "OBJECT", (gin, "Pauldron"), (head_pose, "Output"), (gin, "Pauldron Pose"), "pose empty")  # fmt: skip
        pose = gn.node(t, "GeometryNodeObjectInfo", "pose", props={"transform_space": "RELATIVE"})  # fmt: skip
        gn.link(t, pose_in, "Output", pose, "Object")
        body = _posed(t, head, gin, pose)
        fur = _posed(t, mane, gin, pose)
        fangs = _posed(t, teeth, gin, pose)
        cutc = _posed(t, cuts, gin, pose)
        neck = gn.node(t, "GeometryNodeObjectInfo", "neck", props={"transform_space": "RELATIVE"})  # fmt: skip
        gn.link(t, gin, "Neck", neck, "Object")
        neckless = gn.node(t, "FunctionNodeBooleanMath", "head only or pauldron", props={"operation": "OR"})  # fmt: skip
        gn.link(t, gin, "Head Only", neckless, 0)
        gn.link(t, gin, "Pauldron", neckless, 1)
        no_neck = gn.node(t, "GeometryNodeSwitch", "no neck", props={"input_type": "GEOMETRY"})  # fmt: skip
        gn.link(t, neckless, "Boolean", no_neck, "Switch")
        gn.link(t, neck, "Geometry", no_neck, "False")
        join = gn.node(t, "GeometryNodeJoinGeometry")
        for n, s in ((body, "Geometry"), (fur, "Geometry"), (no_neck, "Output")):
            gn.link(t, n, s, join, "Geometry")
    with gn.stage(t, "2 · Blend head + mane + neck, teeth, cutters"):
        blend = _blob(
            t, (join, "Geometry"), vox, (gin, "Side Fillet"), (gin, "Side Smooth")
        )
        tooth = _blob(t, (fangs, "Geometry"), vox, 0, 0)
        cut = _blob(t, (cutc, "Geometry"), vox, 0, 0)
        solid = _bool(t, "UNION", (blend, "Geometry"), (tooth, "Geometry"), label="head + teeth")  # fmt: skip
        carved = _bool(t, "DIFFERENCE", (solid, "Mesh"), (cut, "Geometry"), label="- cutters")  # fmt: skip
        zero = _math(t, "MULTIPLY", vox, 0.0, "surface (0)")
        band = _math(t, "ADD", (gin, "Side Smooth"), 6.0, "band: smooth + 6")
        soft = _offset_mesh(t, (carved, "Mesh"), vox, (zero, 0), (band, 0), mean=(gin, "Side Smooth"))  # fmt: skip
    with gn.stage(t, "3 · Clip plate, strap slots, flat underside"):
        th = (gin, "Plate Thickness")
        psize = _xyz(t, (gin, "Plate Width"), (gin, "Plate Length"), th, "plate size")
        half = _math(t, "MULTIPLY", th, 0.5)
        plate = _cube(t, (psize, "Vector"), (_xyz(t, 0.0, 0.0, (half, 0)), "Vector"))
        # slots run across the plate (local X), one near each end: the strap comes up
        # through one, over the plate under the neck, and down through the other
        gap = (gin, "Clip Strap Gap")
        ssize = _xyz(t, (gin, "Clip Strap Width"), gap, 100.0, "slot size")
        hl = _math(t, "MULTIPLY", (gin, "Plate Length"), 0.5)
        hg = _math(t, "MULTIPLY", gap, 0.5)
        inset = _math(t, "ADD", (gin, "Clip Bridge"), (hg, 0))
        sy = _math(t, "SUBTRACT", (hl, 0), (inset, 0), "slot centre y")
        nsy = _math(t, "MULTIPLY", (sy, 0), -1.0)
        slots = [
            _cube(t, (ssize, "Vector"), (_xyz(t, 0.0, (y, 0), 0.0), "Vector"))
            for y in (sy, nsy)
        ]
        below = _cube(t, (_xyz(t, 2000.0, 2000.0, 2000.0), "Vector"), (_xyz(t, 0.0, 0.0, -1000.0), "Vector"))  # fmt: skip
        whole = _bool(
            t, "UNION", (soft, "Mesh"), (plate, "Geometry"), label="head + plate"
        )
        part = _bool(t, "DIFFERENCE", (whole, "Mesh"), *[(s, "Geometry") for s in slots], (below, "Geometry"), label="- slots - below plate")  # fmt: skip
    with gn.stage(t, "3b · Head only: back of the skull cut, the mask carved out (glue saddle)"):  # fmt: skip
        # a 2 m cube behind the plane, in the head frame (pupils at the origin), posed
        # with the head; the plane sits under the lobe surface, so the mask carve
        # replaces it with a saddle
        mb = _math(t, "MULTIPLY", (gin, "Mount Back"), (gin, "Side Scale"), "mount plane y")  # fmt: skip
        cy = _math(t, "ADD", (mb, 0), 1000.0, "cutter centre y")
        back = _cube(t, (_xyz(t, 2000.0, 2000.0, 2000.0), "Vector"), (_xyz(t, 0.0, (cy, 0), 0.0), "Vector"))  # fmt: skip
        back_posed = gn.node(t, "GeometryNodeTransform", "place by pose")
        back_posed.inputs["Mode"].default_value = "Matrix"
        gn.link(t, back, "Geometry", back_posed, "Geometry")
        gn.link(t, pose, "Transform", back_posed, "Transform")
        mounts = []
        for k in ("Mount Solid", "Mount Shell"):
            info = gn.node(t, "GeometryNodeObjectInfo", k.lower(), props={"transform_space": "RELATIVE"})  # fmt: skip
            gn.link(t, gin, k, info, "Object")
            mounts.append((info, "Geometry"))
        bust = _bool(t, "DIFFERENCE", (soft, "Mesh"), (back_posed, "Geometry"), *mounts, label="- behind the plane - mask")  # fmt: skip
        bust = _drop_fragments(t, (bust, "Mesh"))
        necked = _switch(t, "GEOMETRY", (gin, "Head Only"), (part, "Mesh"), (bust, "Geometry"), "necked | head only")  # fmt: skip
    with gn.stage(t, "4 · Pauldron: carve the shoulder out of the underside"):
        body_in = gn.node(t, "GeometryNodeObjectInfo", "shoulder", props={"transform_space": "RELATIVE"})  # fmt: skip
        gn.link(t, gin, "Shoulder", body_in, "Object")
        sband = _math(
            t, "DIVIDE", (gin, "Shoulder Clear"), (gin, "Shoulder Voxel Size")
        )
        sband = _math(t, "ADD", (sband, 0), 3.0, "band: clear / voxel + 3")
        grown = _offset_mesh(t, (body_in, "Geometry"), (gin, "Shoulder Voxel Size"), (gin, "Shoulder Clear"), (sband, 0))  # fmt: skip
        armour = _bool(
            t, "DIFFERENCE", (soft, "Mesh"), (grown, "Mesh"), label="- shoulder"
        )
        armour = _drop_fragments(t, (armour, "Mesh"))
        out = _switch(t, "GEOMETRY", (gin, "Pauldron"), (necked, "Output"), (armour, "Geometry"), "necked/head only | pauldron")  # fmt: skip
        smooth = gn.node(t, "GeometryNodeSetShadeSmooth")
        gn.link(t, out, "Output", smooth, "Geometry")
        gn.link(t, smooth, "Geometry", gout, "Geometry")
    gn.arrange(t)
    gn.prune(t)
    return t


def _blob(t, geo, voxel, fillet, smooth):
    """Curves through GN_SDFBlob (head_geo.blob_group)."""
    from head_geo import blob_group

    b = gn.node(t, "GeometryNodeGroup")
    b.node_tree = blob_group()
    gn.link(t, geo[0], geo[1], b, "Geometry")
    for k, v in (("Voxel Size", voxel), ("Fillet", fillet), ("Smooth", smooth)):
        if isinstance(v, tuple):
            gn.link(t, v[0], v[1], b, k)
        else:
            b.inputs[k].default_value = v
    return b


def side_hosts(controls) -> dict[str, bpy.types.Object]:
    """Model/SideHead_<s>: the printed part (host placed on the shoulder when created, for
    the necked mode; the user may move it). Head Only carves Work/Head and
    Print/Mask_Print, so bake the mask before the sides (90_print)."""
    t = side_group(*(bpy.data.collections[f"CTL_{k}"] for k in ("Head", "Cuts", "Teeth", "Mane")))  # fmt: skip
    out = {}
    for s, (mount, pose, neck, paul) in controls.items():
        new = bpy.data.objects.get(f"SideHead_{s}") is None
        obj = gn.host(f"SideHead_{s}", scene.model())
        if new:
            loc, rot = SIDES[s]["host"]
            obj.location = loc
            obj.rotation_euler = [math.radians(a) for a in rot]
        gn.modifier(obj, t, "SideHead", Pose=pose, Neck=neck, Mount_Pose=mount, Mount_Solid="Head", Mount_Shell="Mask_Print", Pauldron_Pose=paul, Shoulder="HeadProxy")  # fmt: skip
        out[s] = obj
    return out


# where the head-only print parts lie in model.blend (print frame, on the floor): clear
# of the bust, so print mode shows them laid out beside it
LAYOUT_X = 300.0


def bake_sides() -> dict[str, bpy.types.Object]:
    """Freeze each evaluated Model/SideHead_<s> (apply base params first) into
    Sides/Side_<s>/SideHead_<s>_Print: a collection per side under a top-level Sides, so
    the heads pack together (`blend print-pack <m> --collection Sides`, one plate) or
    alone (`--collection Side_L`), and stay out of the mask's Print pack. Head Only:
    baked in the print frame, the glue saddle down (head frame +Y to -Z, nose up) and
    laid on the floor at x = +-LAYOUT_X; the live host shows it on the mask. Necked: the
    host's frame (plate down). Same watertight pass as the mask (`kit.mesh.print_safe`).
    Re-run after any change; mesh data is replaced, the objects kept.
    head_geo.show("print") shows these instead of the live hosts."""
    from mathutils import Matrix, Vector

    dg = bpy.context.evaluated_depsgraph_get()
    both = scene.collection("Sides")
    out = {}
    for s in SIDES:
        coll = scene.collection(f"Side_{s}", both)
        host = bpy.data.objects[f"SideHead_{s}"]
        host.hide_viewport = False
        bpy.context.view_layer.update()
        mod = host.modifiers["SideHead"]
        data = bpy.data.meshes.new_from_object(host.evaluated_get(dg))
        name = f"SideHead_{s}_Print"
        data.name = name
        obj = bpy.data.objects.get(name)
        if obj is None:
            obj = bpy.data.objects.new(name, data)
            scene.link(obj, coll)
        else:
            old, obj.data = obj.data, data
            if old.users == 0:
                bpy.data.meshes.remove(old)
        mounted = gn.get_input(mod, "Head Only") and not gn.get_input(mod, "Pauldron")
        if mounted:
            pose = bpy.data.objects[gn.get_input(mod, "Mount Pose")]
            frame = Matrix.Rotation(-math.pi / 2, 4, "X") @ pose.matrix_world.inverted()
            data.transform(frame @ host.matrix_world)
            lo = Vector([min(v.co[i] for v in data.vertices) for i in range(3)])
            hi = Vector([max(v.co[i] for v in data.vertices) for i in range(3)])
            sign = 1.0 if s == "L" else -1.0
            data.transform(Matrix.Translation((sign * LAYOUT_X - (lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))  # fmt: skip
            obj.matrix_world = Matrix.Identity(4)
        else:
            obj.matrix_world = host.matrix_world
        obj.data.materials.clear()
        for mat in host.data.materials:
            obj.data.materials.append(mat)
        print(f"bake_sides {s}: {mesh.print_safe(obj)}")
        out[s] = obj
    return out
