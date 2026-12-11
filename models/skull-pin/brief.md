---
created: 2026-10-25
---
# skull-pin

## Intent
Four long, narrow skull pins for a Hades Halloween costume (2026-10-31): Cerberus (canine), ram, raven and an elongated human skull. Each is a ~60 mm half-round relief with a flat back, worn with a safety pin through a hidden tunnel. All four print together on one plate.

## Requirements
- Length ~60 mm; width 16-24 mm (ram horns may widen it to ~35 mm).
- Relief height 8-10 mm; flat back on z=0; symmetric about the long axis (Y, snout toward +Y).
- Min feature/wall 0.8 mm (2 perimeters, 0.4 mm nozzle); >= 1.2 mm solid skin under every cut (sockets, nostrils, grooves).
- Attach: lengthwise tunnel near the back, Ø2.2 mm round with a teardrop top (support-free), ~25 mm long under the cranium. Safety pin passes through fabric, then the tunnel.
- Print: Bambu P1S, PLA, single filament as-is, one plate, face up, no supports.
- Later (not this round): a 2nd filament (eye inlays via AMS); keep socket geometry inlay-ready.

## Plan
- **Shared GN group** `GN_SkullPin_Relief` (model-specific; promote to `lib/patterns/relief_dome.py` if it proves reusable):
  1. Outline: half-outline Bezier `CTL_<Skull>_Outline` (x >= 0), mirrored across X.
  2. Dome: tri fill + subdivide, z = `Height * (d/dmax)^Edge Power` from distance to the outer edge, plus a `Ridge` crest along the midline; wall of `Edge Height`.
  3. Features (x >= 0 side, mirrored): `CTL_<Skull>_Cuts` closed curves cut down to `Cut Floor` (sockets, nasal cavity), open curves cut `Groove Width` slots (teeth, beak edge); `CTL_<Skull>_Adds` open 3D curves become tubes (horns, brows, cheekbones), radius from the curve point radii.
  4. Everything meets in SDF grids: body ∪ adds ∩ ground box (z >= 0) − cuts → `Smooth` mean filter → mesh at `Voxel Size`.
  5. Pin tunnel (next): SDF cut, inputs `Pin Diameter`, `Pin Length`, `Pin Z`.
  6. Skin: `Cut Floor` has a GN min of 1.2 mm.
- **Parts** (Model objects, one row 35 mm apart):
  - `Skull_Cerberus`: long snout outline, sockets, nostrils, teeth row.
  - `Skull_Ram`: outline, sockets, horn curls (union).
  - `Skull_Raven`: cranium + long beak, sockets, beak slit.
  - `Skull_Human`: stretched cranium, sockets, nasal cavity, teeth.
- **Builders:** `10_relief_group.py` (GN group), `20_skulls.py` (Control defaults if missing + 4 hosts).
- **Params:** per-skull scoped keys (`"Skull_Ram/Height"`); variants slim / bold / sharp.
- **Print:** `[print] collection = "Model"`, no supports; optional coupon pack for tunnel Ø 2.0 / 2.2 / 2.5 against the real safety pin.
- **Sessions:** (1) GN group + 4 outlines + dome + sockets, variant grid; (2) details, pin tunnel, `just check`; (3) print-pack, `/bambi:print`.
