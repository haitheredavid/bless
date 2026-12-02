# Site context

A georeferenced backdrop around a model: Blosm terrain, OSM building massing and ground, Google Photorealistic 3D Tiles or any OGC 3D Tiles root, linked into `Ref/Context` from gitignored `out/context/`. Never exported.

## When to use
- A CADMapper-like backdrop around a design: `terrain` + `buildings` + `ground`.
- Look-dev against the real surroundings: `photoreal` (Google) or `tiles` (any 3D Tiles root URL).
- Not for editable or analysis geometry (viewshed blockers): use `blend context fetch`. Both share `model.toml [site]`.

## Setup (once)
- Blosm ≥ 2.8.2: the Gumroad build (`prochitecture.gumroad.com/l/blender-osm`, $0 allowed) via Preferences → Get Extensions → Install from Disk, or a zip of the GitHub `release` branch (`vvoovv/blosm`) with `Blender --command extension install-file -r user_default -e blosm.zip`. A Blender already running when you install needs the add-on enabled in it too.
- Preferences → System → Allow Online Access.
- Blosm preferences: Data directory `~/Library/Caches/blosm` (create it first), plus a Google 3D Tiles key **or** a Cesium ion token. The user types these; the agent never reads them.

`model.toml` (the `[site.blosm]` values shown are the defaults):

```toml
[site]
lon = -71.0985
lat = 42.3469
size = 1200                # shared with `blend context fetch`

[site.blosm]
layers = ["terrain", "buildings", "ground"]   # also: "photoreal", "tiles"
size = 1000                # m, square Blosm imports; default min([site] size, 1000)
photoreal_lod = "lod3"     # lod1..lod5
photoreal_via = "google"   # or "cesium_ion"
tiles_url = ""             # tileset.json root; required for the "tiles" layer
tiles_error = 30.0         # geometric error for "tiles"; halve it for more detail
```

## Steps
1. Assert the file path (`blender-mcp-guide.md`).
2. Put `lib/` on `sys.path` and reload `kit`, as `build_all.py` does.
3. `fetch` once per layer, one MCP call each, in `kit.blosm.LAYERS` order. Then `stash()` and `link()`.
4. One `look`, then save.
5. Log it: `blend step <m> site-context`.

## bpy
```python
import importlib, sys
from pathlib import Path
import bpy

assert bpy.data.filepath.endswith("models/<m>/model.blend"), bpy.data.filepath
LIB = Path(bpy.path.abspath("//")).parents[1] / "lib"
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))
for name in sorted(n for n in sys.modules if n.split(".")[0] == "kit"):
    importlib.reload(sys.modules[name])
from kit import blosm

print(blosm.fetch("terrain"))   # next calls: "buildings", "ground", "photoreal"
```
```python
print(blosm.stash(), blosm.link(), blosm.attribution())
```

`blosm.reset()` unlinks everything and clears Blosm's scene origin (needed after changing `[site]` lon/lat). Files in `out/context/` stay.

## Gotchas
- Google Map Tiles terms: no storing tiles, no derived models. Photoreal stays a gitignored visual reference; put `kit.blosm.attribution()` on any image you share.
- Quota: each photoreal fetch is one root request, 1000 free per month. Start at 400-1000 m and `lod3`.
- `lod6` is Blosm Pro only.
- Esri: only **3D Tiles** services work, with `tiles_url` set to the service's `tileset.json` root. I3S scene layers don't.
- Cesium OSM Buildings is OSM data: the `buildings` layer gives the same massing without an ion asset.
- Blosm projects OSM and terrain with a spherical transverse Mercator; the instancer's `ctx_scale` removes the 0.2 % drift against `[site]` data. Don't reset that scale.
- Photoreal z is fitted by rays against the terrain (`z_from`). If it reads `bbox`, nudge the `CTX_Photoreal` z by hand.
- `buildings` and `ground` drape on the terrain staged in the same sitting: fetch `terrain` first, then stash all layers in one `stash()`. Roads, paths and areas stay live Shrinkwrap/Boolean modifiers aimed at that terrain, and `ground.blend` keeps its own copy as the target. Stashing terrain on its own first leaves the roads floating at Blosm's raw height (~20 m up).
- Progressive import must be off over MCP (it returns before the data exists); `fetch` turns it off.
- OSM comes from Blosm's "OSM data server" preference, but `fetch` downloads the bbox itself (180 s timeout) into `out/context/osm_<lat>_<lon>_<size>.osm` and gives Blosm the file. Blosm's own download gives up after 30 s without a byte, and Overpass took ~60 s for a 400 m Boston block. `buildings` and `ground` share the file; delete it to pull fresh OSM data.
- `CTX_Buildings` holds a hidden `Terrain_envelope`: Blosm's boolean helper for draping. Leave it.
- OSM buildings and ways that cross the edge are kept whole, so they overhang the terrain square. Only 3D Tiles are clipped.
- `look` frames only the instancer empties (0 × 0 m) and sees nothing inside collection instances. Aim the viewport's `region_3d` (location, distance, rotation) and take a `viewport` look instead.
- Viewport near clip: the template's 0.1 mm near clip leaves ~100 m of depth precision at 400 m, so terrain draws over roofs and ground shards through it. `link()` and every `build_all` (`kit.scene.fit_viewport`) widen it to ≥ 0.1 m–10 km while `Ref/Context` holds anything; `reset()` restores it. If you see shards, re-run `blosm.link()` before suspecting the geometry.
- A long import can outlast the MCP call. Let Blender finish and check for `Work/CTX_<Layer>` before retrying; lower `size` or `photoreal_lod` if it repeats.
- Studio `blend render/views` ignore instancer empties: render context shots live or with F12.
- Publishing the context to Speckle (OSM and terrain only, never photoreal; `blender-sessions` is public, so stamp `blosm.attribution()`): don't publish the instancers. The connector's instance unpacker ships hidden collection members too (envelope slabs, profile curves). Flatten the visible instances instead: `MESH` entries of `depsgraph.object_instances` → `meshes.new_from_object` → temp objects in Work at `inst.matrix_world`, `kit.speckle.publish(cfg, mid, objects)` to model `<m>/context`, then delete them. Each curve also yields a `CURVE` entry, which would double the roads.
- After a fresh clone `out/context/` is empty: re-run fetch, stash, link.
- Move the whole context with `CTX_Site`; `link()` keeps its location. In an mm model it carries the ×1000 scale.

## Models
- none yet (fenway-viewshed session 3 is the planned first use)
