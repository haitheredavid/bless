---
created: 2026-11-30
---
# fenway-viewshed

## Intent
Fenway (Boston) viewshed base: layered blockers (terrain, buildings, foliage), landmark targets, a design massing on a user-placed site, and observer/target/custom point sets; built from public GIS data or by hand. Setup only: no visibility computation yet.

## Requirements
- 1200 m square centred on Fenway Park (-71.0985, 42.3469), local transverse Mercator, metres, +Y true north.
- z = NAVD88 m − `data/site.json` `datum_m`; building bases sink 1 m below ground.
- Layers: `VS_Blockers` (terrain, buildings, foliage; data and hand variants), `VS_Targets` (landmarks), `VS_Designs` (massing options), `VS_Points` (observers, target samples, custom CSV sets).
- `[site] context` picks what builds: `data` (GIS), `hand` (Control curves traced over the ortho) or `both`.
- Data: USGS 3DEP + USGS imagery (public domain), Boston Planning roofprints + BPRD trees (ODC PDDL), OSM via Esri/Overpass (ODbL, © OpenStreetMap contributors). Attribution in `data/sources.json`.
- Google 3D Tiles and Cesium OSM Buildings are visual references only: never in `Model`, never committed, never published.

## Plan
- Builders: `10_layers` (collections, materials, `CTL_Hand`), `20_terrain` (DEM grid / hand ground quad), `30_buildings` (`BLD_<id>` prisms / `HND_*` massings), `35_foliage` (trees GN), `40_targets` (Citgo sign box, Fenway Park massing), `50_design` (`DSN_Massing_A` on `CTL_Site_A`), `60_points` (observers, target samples, CSV sets). Shared helpers and GN groups in `builders/vs.py`.
- Control: `CTL_Site_A` (design footprint), `CTL_Observer_Path`, `CTL_Target_*`, `CTL_Hand/CTL_Hand_*` (traced blocks, `height` prop), `CTL_Hand_Trees`.
- Params: massing height (`low`/`base`/`tall` variants), sink, crown scale, observer spacing, eye height, sample density, point radius.
- Session 1: build the data model, pick the design site with the user, set the observer path.
- Session 2: hand-traced blocks and trees, compare with data.
- Session 3: Google / Cesium OSM 3D Tiles references via Blosm, linked from `out/` into `Ref`.
