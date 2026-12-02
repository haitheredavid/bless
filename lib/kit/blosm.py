"""Site context through the Blosm add-on: terrain, OSM massing/ground and 3D Tiles.

Each layer is imported by Blosm, staged in Work, written to a gitignored
out/context/<layer>.blend and linked into Ref/Context as a collection instance, so
model.blend stays light and third-party tiles never reach git, Speckle or exports.
The origin is model.toml [site] lon/lat, shared with `blend context fetch`. Keys and
tokens stay in Blosm's preferences; nothing here reads out or prints their values.

    from kit import blosm
    blosm.config()                    # model.toml [site] + [site.blosm]
    for layer in blosm.config()["layers"]:
        blosm.fetch(layer)            # one Blosm import per MCP call, in LAYERS order
    blosm.stash()                     # Work/CTX_* -> out/context/*.blend, local data dropped
    blosm.link()                      # instances under Ref/Context, parented to CTX_Site
    blosm.attribution()               # credit line for any image you share
    blosm.reset()                     # unlink everything and forget the Blosm origin
"""

import importlib
import json
import math
import os
import sys
import tomllib
import urllib.request
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

from kit import scene

LAYERS = (
    "terrain",
    "buildings",
    "ground",
    "photoreal",
    "tiles",
)  # also the fetch order
LODS = ("lod1", "lod2", "lod3", "lod4", "lod5")  # lod6 is Blosm Pro only
VIA = ("google", "cesium_ion")
CONTEXT, SITE = "Context", "CTX_Site"  # Ref/Context (= scene.CONTEXT), parent empty
WGS84_A, WGS84_E2 = 6378137.0, 0.00669437999014
ATTRIBUTION = {
    "terrain": "Terrain: AWS Terrain Tiles (SRTM and others)",
    "buildings": "© OpenStreetMap contributors (ODbL)",
    "ground": "© OpenStreetMap contributors (ODbL)",
}  # photoreal/tiles credits come from Blosm per import
_OSM_GROUND = ("water", "forests", "vegetation", "highways", "railways")
_TILES = ("photoreal", "tiles")


def _name(layer: str) -> str:
    """Staged/linked collection, instancer object and file stem of a layer."""
    return "CTX_" + layer.capitalize()


def _module() -> str | None:
    """The loaded Blosm module name: bl_ext.<repo>.blosm, or blosm as a legacy add-on."""
    return next(
        (
            m
            for m in sys.modules
            if m == "blosm" or (m.startswith("bl_ext.") and m.endswith(".blosm"))
        ),
        None,
    )


def _addon():
    """(Blosm module name, its preferences)."""
    name = _module()
    if name is None:
        raise RuntimeError("Blosm not enabled: install it (workflows/site-context.md)")
    return name, bpy.context.preferences.addons[name].preferences


def _number(table: dict, section: str, key: str, lo: float, hi: float, default):
    value = table.get(key, default)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not lo <= value <= hi
    ):
        raise ValueError(f"[{section}] {key} must be {lo:g}..{hi:g}")
    return float(value)


def _choice(table: dict, key: str, allowed: tuple, default: str) -> str:
    value = table.get(key, default)
    if value not in allowed:
        raise ValueError(f"[site.blosm] {key} must be one of {', '.join(allowed)}")
    return value


def config() -> dict:
    """model.toml [site] and [site.blosm] next to the open .blend, validated."""
    with open(bpy.path.abspath("//model.toml"), "rb") as f:
        site = tomllib.load(f).get("site", {})
    if "lon" not in site or "lat" not in site:
        raise ValueError(
            "model.toml has no [site] lon/lat (see workflows/site-context.md)"
        )
    b = site.get("blosm", {})
    site_size = _number(site, "site", "size", 100, 5000, 1200)
    layers = b.get("layers", ["terrain", "buildings", "ground"])
    if not isinstance(layers, list) or any(layer not in LAYERS for layer in layers):
        raise ValueError(f"[site.blosm] layers must be a subset of {list(LAYERS)}")
    tiles_url = b.get("tiles_url", "")
    if not isinstance(tiles_url, str):
        raise ValueError("[site.blosm] tiles_url must be a string")  # noqa: TRY004
    if "tiles" in layers and not tiles_url:
        raise ValueError("[site.blosm] tiles_url is required for the tiles layer")
    tiles_error = b.get("tiles_error", 30.0)
    if (
        isinstance(tiles_error, bool)
        or not isinstance(tiles_error, (int, float))
        or tiles_error <= 0
    ):
        raise ValueError("[site.blosm] tiles_error must be > 0")
    ground_z = 0.0
    site_json = Path(bpy.path.abspath("//data/site.json"))
    if site_json.exists():
        ground_z = float(json.loads(site_json.read_text()).get("ground_origin_z", 0.0))
    return {
        "lon": _number(site, "site", "lon", -180, 180, None),
        "lat": _number(site, "site", "lat", -85, 85, None),
        "size": _number(b, "site.blosm", "size", 100, 3000, min(site_size, 1000)),
        "layers": layers,
        "photoreal_lod": _choice(b, "photoreal_lod", LODS, "lod3"),
        "photoreal_via": _choice(b, "photoreal_via", VIA, "google"),
        "tiles_url": tiles_url,
        "tiles_error": float(tiles_error),
        "ground_z": ground_z,
    }


def _radii(lat: float) -> tuple[float, float]:
    """WGS84 prime-vertical (N) and meridional (M) radii of curvature at lat."""
    w = 1 - WGS84_E2 * math.sin(math.radians(lat)) ** 2
    return WGS84_A / math.sqrt(w), WGS84_A * (1 - WGS84_E2) / w**1.5


def extent(cfg: dict) -> tuple[float, float, float, float]:
    """(min_lat, max_lat, min_lon, max_lon) of the size x size square at the origin."""
    h = cfg["size"] / 2
    n, m = _radii(cfg["lat"])
    dlat = math.degrees(h / m)
    dlon = math.degrees(h / (n * math.cos(math.radians(cfg["lat"]))))
    return cfg["lat"] - dlat, cfg["lat"] + dlat, cfg["lon"] - dlon, cfg["lon"] + dlon


def _tm_scale(lat: float) -> tuple[float, float, float]:
    """Instancer scale taking Blosm's spherical transverse Mercator (OSM, terrain) to
    the ellipsoidal one [site] data uses; about 0.2 %. 3D Tiles are exact ENU."""
    n, m = _radii(lat)
    return n / WGS84_A, m / WGS84_A, 1.0


def _file(layer: str) -> str:
    return os.path.realpath(bpy.path.abspath(f"//out/context/{layer}.blend"))


def _library(layer: str) -> bpy.types.Library | None:
    path = _file(layer)
    return next(
        (
            lib
            for lib in bpy.data.libraries
            if os.path.realpath(bpy.path.abspath(lib.filepath)) == path
        ),
        None,
    )


def _staged(layer: str) -> bpy.types.Collection | None:
    """The local (not linked) CTX_<Layer> collection staged in Work, if any."""
    coll = bpy.data.collections.get((_name(layer), None))
    work = bpy.data.collections.get((scene.WORK, None))
    if coll is None or work is None or coll not in work.children[:]:
        return None
    return coll


def _drop(coll: bpy.types.Collection) -> int:
    """Remove coll, its objects and the meshes/materials/images/node groups only they
    used, plus Blosm asset libraries left with nothing linked from them."""
    objs = list(coll.all_objects)
    data, mats, images, groups = {}, {}, {}, {}
    for o in objs:
        if o.data is not None:
            data[o.data] = None
        for mod in o.modifiers:
            if mod.type == "NODES" and mod.node_group is not None:
                groups[mod.node_group] = None
        for slot in o.material_slots:
            if slot.material is None:
                continue
            mats[slot.material] = None
            tree = slot.material.node_tree
            for node in tree.nodes if tree else ():
                if node.type == "TEX_IMAGE" and node.image is not None:
                    images[node.image] = None
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    for blocks in (data, mats, images, groups):  # dependency order: users reach 0
        dead = [b for b in blocks if not b.library and b.users == 0]
        if dead:
            bpy.data.batch_remove(dead)
    bpy.data.collections.remove(coll)
    name = _module()
    if name is None:
        return len(objs)
    root = os.path.realpath(os.path.dirname(sys.modules[name].__file__ or "")) + os.sep
    used = {i.library for i in bpy.data.user_map() if i.library}
    for lib in list(
        bpy.data.libraries
    ):  # Blosm links its asset .blends while importing
        path = os.path.realpath(bpy.path.abspath(lib.filepath))
        if path.startswith(root) and lib not in used:
            bpy.data.libraries.remove(lib)
    return len(objs)


def _unlink(layer: str) -> None:
    """Remove a layer's Ref instancer and library, freeing the CTX_<Layer> name."""
    obj = bpy.data.objects.get((_name(layer), None))
    if obj is not None and obj.instance_type == "COLLECTION":
        bpy.data.objects.remove(obj, do_unlink=True)
    lib = _library(layer)
    if lib is not None:
        bpy.data.libraries.remove(lib)


def _set(settings, prop: str, value) -> None:
    rna = settings.bl_rna.properties.get(prop)
    if rna is None or (rna.type == "ENUM" and value not in rna.enum_items):
        raise RuntimeError(f"Blosm {prop} has no {value!r}; update Blosm")
    setattr(settings, prop, value)


def _meshes(coll: bpy.types.Collection) -> list[bpy.types.Object]:
    return [o for o in coll.all_objects if o.type == "MESH"]


def _bbox_z(objs: list[bpy.types.Object]) -> tuple[float, float]:
    zs = [(o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box]
    return min(zs), max(zs)


def _hit(objs: list[bpy.types.Object], x: float, y: float) -> float | None:
    """World z of the topmost surface of objs under world (x, y), or None."""
    deps = bpy.context.evaluated_depsgraph_get()
    top = _bbox_z(objs)[1] + 10.0
    best = None
    for o in objs:
        inv = o.matrix_world.inverted()
        direction = (inv.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized()
        ok, loc, _normal, _index = o.evaluated_get(deps).ray_cast(
            inv @ Vector((x, y, top)), direction
        )
        if ok:
            z = (o.matrix_world @ loc).z
            best = z if best is None else max(best, z)
    return best


def _clip(objs: list[bpy.types.Object], h: float) -> None:
    """Cut meshes to the world square |x|, |y| <= h (3D Tiles overshoot the extent)."""
    done = set()
    for o in objs:
        if o.data in done:
            continue
        done.add(o.data)
        inv = o.matrix_world.inverted()
        normals = o.matrix_world.to_3x3().transposed()  # world plane normal -> local
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for n in (
            Vector((1, 0, 0)),
            Vector((-1, 0, 0)),
            Vector((0, 1, 0)),
            Vector((0, -1, 0)),
        ):
            bmesh.ops.bisect_plane(
                bm,
                geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                plane_co=inv @ (n * h),
                plane_no=(normals @ n).normalized(),
                clear_outer=True,
            )
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()


def _fit_z(cfg: dict, layer: str, meshes: list[bpy.types.Object]) -> tuple[float, str]:
    """(z, z_from): instancer z that puts the layer's ground at cfg["ground_z"]."""
    ground_z = cfg["ground_z"]
    terrain = _staged("terrain")
    if layer == "terrain":
        z0 = _hit(meshes, 0.0, 0.0)
        if z0 is None:
            raise RuntimeError("terrain has no surface at the origin")
        return ground_z - z0, "rays"
    if layer not in _TILES:
        return (terrain["ctx_z"] if terrain else ground_z), "terrain"
    sx, sy, _ = _tm_scale(cfg["lat"])
    t_meshes = _meshes(terrain) if terrain else []
    q = cfg["size"] / 4
    d = []
    for i in range(9):
        for j in range(9):
            x, y = -q + i * q / 4, -q + j * q / 4
            ref = ground_z
            if terrain:
                ref = _hit(t_meshes, x / sx, y / sy)
                if ref is None:
                    continue
                ref += terrain["ctx_z"]
            z = _hit(meshes, x, y)
            if z is not None:
                d.append(z - ref)
    if len(d) < 20:
        return ground_z - _bbox_z(meshes)[0], "bbox"
    d.sort()
    return -d[len(d) // 10], "rays"  # 10th percentile skips roofs and trees


def _osm_file(base: str, prefs, cfg: dict) -> str:
    """The [site.blosm] extent as an .osm file in out/context/, downloaded once from
    Blosm's OSM data server. Blosm's own download gives up after 30 s without a byte,
    which Overpass routinely exceeds for a city block."""
    min_lat, max_lat, min_lon, max_lon = extent(cfg)
    path = Path(bpy.path.abspath("//out/context")) / (
        f"osm_{cfg['lat']:.6f}_{cfg['lon']:.6f}_{cfg['size']:g}.osm"
    )
    if path.exists() and path.stat().st_size > 0:
        return str(path)
    servers = importlib.import_module(base + ".app.blender").BlenderApp.osmServers
    url = f"{servers[prefs.osmServer]}/api/map?bbox={min_lon},{min_lat},{max_lon},{max_lat}"
    req = urllib.request.Request(
        url, headers={"User-Agent": "blender-sessions kit.blosm"}
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    try:
        with urllib.request.urlopen(req, timeout=180) as r, open(part, "wb") as f:
            f.write(r.read())
    except OSError as e:
        part.unlink(missing_ok=True)
        raise RuntimeError(
            f"OSM download from {prefs.osmServer} failed ({e}); "
            "pick another OSM data server in Blosm preferences"
        ) from e
    part.rename(path)
    return str(path)


def fetch(layer: str) -> dict:
    """Run one Blosm import and stage the result in Work/CTX_<Layer>."""
    if layer not in LAYERS:
        raise ValueError(f"layer must be one of {', '.join(LAYERS)}")
    cfg = config()
    if layer not in cfg["layers"]:
        raise ValueError(f"add '{layer}' to [site.blosm] layers")
    base, prefs = _addon()
    if not bpy.data.filepath:
        raise RuntimeError("save model.blend first")
    if not bpy.app.online_access:
        raise RuntimeError("allow Online Access in Preferences > System")
    if not prefs.dataDir or not os.path.isdir(bpy.path.abspath(prefs.dataDir)):
        raise RuntimeError("Blosm preferences: set an existing Data directory")
    if layer == "photoreal":
        if cfg["photoreal_via"] == "google" and not prefs.googleMapsApiKey:
            raise RuntimeError("Blosm preferences: Google 3D Tiles key is empty")
        if cfg["photoreal_via"] == "cesium_ion" and not prefs.cesiumIonAccessToken:
            raise RuntimeError("Blosm preferences: Cesium ion access token is empty")
    osm = layer in ("buildings", "ground")
    terrain = _staged("terrain")
    if osm and "terrain" in cfg["layers"] and terrain is None:
        raise RuntimeError(
            "fetch('terrain') first in this sitting: OSM layers drape on the staged terrain"
        )
    sc = bpy.context.scene
    if "lat" in sc:
        if abs(sc["lat"] - cfg["lat"]) > 1e-9 or abs(sc["lon"] - cfg["lon"]) > 1e-9:
            raise RuntimeError(
                "scene lat/lon differ from [site]; run kit.blosm.reset() first"
            )
    else:  # Blosm's origin, because relativeToInitialImport is on
        sc["lat"], sc["lon"] = cfg["lat"], cfg["lon"]

    _unlink(layer)
    old = _staged(layer)
    if old is not None:
        _drop(old)
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

    s = sc.blosm
    values: dict[str, object] = dict(
        zip(("minLat", "maxLat", "minLon", "maxLon"), extent(cfg), strict=True),
        relativeToInitialImport=True,
        progressiveImport=False,  # modal: returns before the data exists
    )
    if layer == "terrain":
        values |= {
            "dataType": "terrain",
            "terrainResolution": "1",
            "terrainPrimitiveType": "quad",
            "terrainReductionRatio": "1",
        }
    elif osm:
        t_meshes = _meshes(terrain) if terrain else []
        values |= {
            "dataType": "osm",
            "osmSource": "file",
            "osmFilepath": _osm_file(base, prefs, cfg),
            "mode": "3Dsimple",
            "singleObject": True,
            "buildings": layer == "buildings",
            **dict.fromkeys(_OSM_GROUND, layer == "ground"),
            "terrainObject": t_meshes[0].name if t_meshes else "",
        }
    else:
        values |= {"dataType": "3d-tiles", "join3dTilesObjects": True}
        if layer == "photoreal":
            values |= {
                "threedTilesSource": "google",
                "google3dTilesAccessVia": cfg["photoreal_via"],
                "lodOf3dTiles": cfg["photoreal_lod"],
            }
        else:
            values |= {
                "threedTilesSource": "custom",
                "threedTilesUrl": cfg["tiles_url"],
                "geometricError": cfg["tiles_error"],
            }
    for prop, value in values.items():
        _set(s, prop, value)

    objs_before = {o.session_uid for o in bpy.data.objects}
    colls_before = {c.session_uid for c in bpy.data.collections}
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(window=window, area=area, region=region):
        try:
            result = bpy.ops.blosm.import_data()
        except RuntimeError as e:  # bpy.ops raises on a reported error
            msg = str(e).strip().replace("\n", " ")
            raise RuntimeError(f"Blosm {layer} import failed: {msg}") from e
    if result != {"FINISHED"}:
        raise RuntimeError(
            f"Blosm {layer} import cancelled; see the Blender system console"
        )

    new = [o for o in bpy.data.objects if o.session_uid not in objs_before]
    if layer in _TILES:  # before moving: Blosm drops credits of emptied collections
        attribution = importlib.import_module(
            base + ".threed_tiles.attribution"
        ).get_copyright(s)
    else:
        attribution = ATTRIBUTION[layer]
    stage = scene.collection(_name(layer), parent=scene.work())
    for o in new:
        scene.link(o, stage)
    for c in list(bpy.data.collections):
        if c.session_uid not in colls_before and c != stage and not c.all_objects:
            bpy.data.collections.remove(c)
    bpy.context.view_layer.update()

    meshes = _meshes(stage)
    if not meshes:
        raise RuntimeError(f"Blosm {layer} import produced no mesh")
    summary = {}
    if layer in _TILES:
        _clip(meshes, cfg["size"] / 2)
        bpy.context.view_layer.update()
        lo, hi = _bbox_z(meshes)
        if abs(lo + hi) / 2 > 1e5:  # not rebased: float32 loss, ctx_z still places it
            summary["precision"] = "ecef"
    z, z_from = _fit_z(cfg, layer, meshes)
    stage["ctx_layer"] = layer
    stage["ctx_z"] = z
    stage["ctx_scale"] = (
        [1.0, 1.0, 1.0] if layer in _TILES else list(_tm_scale(cfg["lat"]))
    )
    stage["ctx_attribution"] = attribution
    for m in {o.data for o in meshes}:
        m.calc_loop_triangles()
    return {
        "layer": layer,
        "objects": len(new),
        "tris": sum(len(o.data.loop_triangles) for o in meshes),
        "z": round(z, 3),
        "z_from": z_from,
        "attribution": attribution,
        **summary,
    }


def stash() -> list[str]:
    """Write every staged layer to out/context/<layer>.blend and drop the local data.
    Returns the written paths relative to the model dir.

    All layers are written before any is dropped: Blosm drapes roads and areas with
    Shrinkwrap/Boolean modifiers that target the staged terrain, so ground.blend must
    be written while that terrain still exists (it carries its own copy as the target).
    """
    staged = [(layer, coll) for layer in LAYERS if (coll := _staged(layer))]
    written = []
    for layer, coll in staged:
        path = Path(bpy.path.abspath("//out/context")) / f"{layer}.blend"
        path.parent.mkdir(parents=True, exist_ok=True)
        _unlink(layer)  # never overwrite a file this session has loaded
        bpy.data.libraries.write(
            str(path),
            {coll, *coll.all_objects},
            path_remap="ABSOLUTE",  # tile textures stay in the Blosm data dir
            fake_user=True,
            compress=True,
        )
        written.append(f"out/context/{layer}.blend")
    for _layer, coll in reversed(staged):  # dependants before the terrain they wrap
        _drop(coll)
    return written


def link() -> dict:
    """Instance each stashed layer of [site.blosm] layers under Ref/Context."""
    cfg = config()
    ctx = scene.collection(CONTEXT, parent=scene.collection(scene.REF))
    per_bu = bpy.context.scene.unit_settings.scale_length or 1.0  # metres per BU
    site = bpy.data.objects.get((SITE, None))
    if site is None:
        site = bpy.data.objects.new(SITE, None)
        site.empty_display_type = "PLAIN_AXES"
        site.empty_display_size = 10 / per_bu
        site.scale = (1 / per_bu,) * 3  # Blosm data is in metres
        ctx.objects.link(site)
    linked, missing = [], []
    for layer in cfg["layers"]:
        name = _name(layer)
        if not os.path.exists(_file(layer)):
            missing.append(layer)
            continue
        lib = _library(layer)
        if lib is not None:
            lib.reload()
            coll = bpy.data.collections.get((name, lib.filepath))
        else:
            with bpy.data.libraries.load(
                f"//out/context/{layer}.blend", link=True, relative=True
            ) as (src, dst):
                if name not in src.collections:
                    raise RuntimeError(
                        f"out/context/{layer}.blend has no {name}; fetch and stash again"
                    )
                dst.collections = [name]
            coll = dst.collections[0]
        if coll is None:
            raise RuntimeError(
                f"out/context/{layer}.blend has no {name}; fetch and stash again"
            )
        obj = bpy.data.objects.get((name, None))
        if obj is None:
            obj = bpy.data.objects.new(name, None)
            ctx.objects.link(obj)
        obj.instance_type = "COLLECTION"
        obj.instance_collection = coll
        obj.parent = site
        obj.matrix_parent_inverse = Matrix()
        obj.location = (0.0, 0.0, coll["ctx_z"])
        obj.scale = tuple(coll["ctx_scale"])
        obj.hide_select = True
        linked.append(name)
    scene.fit_viewport()  # metre-scale near clip, or terrain draws over roofs
    return {"linked": linked, "missing": missing}


def attribution() -> str:
    """Credits of the linked layers, for any image that shows them."""
    texts = [
        c.get("ctx_attribution", "")
        for c in bpy.data.collections
        if c.library and c.name.startswith("CTX_")
    ]
    return "; ".join(dict.fromkeys(t for t in texts if t))


def reset() -> dict:
    """Unlink the context and forget Blosm's origin. Files in out/context/ stay."""
    removed = {"objects": 0, "libraries": 0, "staged": 0}
    ctx = bpy.data.collections.get((CONTEXT, None))
    for o in list(ctx.all_objects) if ctx else ():
        bpy.data.objects.remove(o, do_unlink=True)
        removed["objects"] += 1
    root = os.path.realpath(bpy.path.abspath("//out/context")) + os.sep
    for lib in list(bpy.data.libraries):
        if os.path.realpath(bpy.path.abspath(lib.filepath)).startswith(root):
            bpy.data.libraries.remove(lib)
            removed["libraries"] += 1
    for layer in LAYERS:
        coll = _staged(layer)
        if coll is not None:
            _drop(coll)
            removed["staged"] += 1
    sc = bpy.context.scene
    for key in ("lat", "lon", "height_offset"):
        if key in sc:
            del sc[key]
    scene.fit_viewport()  # back to the model's own clip range
    return removed
