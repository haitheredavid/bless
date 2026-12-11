# 2026-11-30 context-build

## Goal
build data context, pick design site

## Steps
<!-- `blend history fenway-viewshed` has the full step log; summarise the arc here. -->
- `blend context fetch`: terrain 241×241 (−7.2…8.8 m NAVD88, datum −10), ortho 2048², 743 Boston roof parts, 1,676 BPRD trees. OSM path also checked (620 parts via esri-osm, 479 Overpass trees) and Boston data restored.
- FenwayPark target switched from B018934 (4 Jersey St, a 1,500 m² corner building) to B018936 (24 Jersey St, the grandstand, 10 parts, 40.4 m).
- build-context: first build_all: 573 `BLD_*`, `CTX_Trees`, Citgo + Fenway targets, `DSN_Massing_A` (46 m span), 61 observers, ~23k target samples, `PCD_sample`.
- Site A kept at the default (centre 100,100, 40×60 m over the Pike east of the Brookline Ave bridge).
- observer-path: `CTL_Observer_Path` = Brookline Ave carriageway from OSM, Kenmore Sq → past the park (42 observers, eye z 13.9–19.6).
- reseed-fenway-target: prisms snapped to 1 cm before triangulating (33 buildings had degenerate caps); Fenway ring sliver-closed (was pinched → 4 non-manifold edges).
- samples-original-space: TargetSamples Collection Info RELATIVE crashed headless `blend views` (SIGBUS in Distribute on re-evaluation); ORIGINAL is stable.
- follow-control: Control-reading Object Info in RELATIVE space pinned massings to Control objects, which the studio doesn't re-place (they rendered ~1700× too big). Hosts are now parented to their Control object; Control inputs are ORIGINAL, Ground RELATIVE.

## Outcome
Data model complete and verified: `just check` passes (CTX_Terrain 960 open-border edges, every BLD_* closed); `just views` renders aerial/plan/site. Moving `CTL_Site_A` moves and re-grounds the massing live; `tall`/`base` variants give 91/46 m spans.

## Next
- Session 2: hand-traced blocks (`CTL_Hand_*`, `height` prop) + `CTL_Hand_Trees`, compare `context = "both"` / `"hand"`.
- Session 3: Google / Cesium OSM 3D Tiles references via Blosm (user prerequisites first).
- Studio renders: TargetSamples points land off-model (ORIGINAL space under the studio pivot); fine for analysis, invisible at render scale.
