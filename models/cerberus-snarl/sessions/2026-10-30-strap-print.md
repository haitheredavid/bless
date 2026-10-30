# 2026-10-30 strap-print

## Goal
Temple strap slots (25 x 4 mm) at Mask Back, then print setup: upright vs split at the brow, then just print-pack cerberus-snarl

## Steps
<!-- `blend history cerberus-snarl` has the full step log; summarise the arc here. -->
- Setup: the agent ran in a Linux container. Blender is on the Mac, and the MCP bridge connected once the add-on server was started. The add-on is at protocol 13 (15 expected) and `look` can't capture, so views were Workbench renders into `out/look.png` through a temporary camera (removed).
- Placement, by ray profile of the bake at the back edge: the eye-level band (z +0..+10) is open (the out-sight path); the tuft roots are solid at +6..+42; the cheek lobe (−54..−14) sits over the wearer's ear. The upper lobe (+46..+78) has a clean 2.0–3.2 mm wall facing out.
- 43: `GN_Snarl_Mask` gained the Strap Height / Width / Gap / Bridge knobs and a stadium cutter a side (`_strap_slots`, |x| 75–125) in the shell DIFFERENCE, before the mane union, so tufts are never pierced. Values are 60 / 25 / 4 / 8; the strap goes in through the slot and out the lobe's open back, round the bridge.
- `checks.py`: slots open (rays at the centre and both end arcs) and bridges present. A negative test (Strap Height 35 against the +60 bake) fails as it should.
- Print orientation measured on the bake: upright 347 cm² overhang on fang tips, 1 mm Z spare; back-down 200 cm² with the planar back cut on the bed. The user chose **back-down, one piece**: `[[print.part]] rotate = [-90, 0, 0]`, supports auto, strap hardware and assembly in `model.toml`. The brief's ≤ 250 footprint was relaxed to the 256 bed.
- User review, from an annotated screenshot (copied off the Mac's Desktop through Blender), plus renders from below and the low side:
  - the muzzle was open underneath, with the fangs on a 2 mm rim;
  - the two "voids" are the sight cones: the eye-level side channel and the flat inner cone face beside the muzzle;
  - the user wants a crown strap.
- 44 palate + crown:
  - forward of `Palate Back` −45 (the face offset ends ~−39) the hollow stops one Wall above the Lip Line, so the muzzle and the cheek undersides keep a floor the fangs root in; the mouth stays open behind it;
  - crown slot on the midline through the dome top (`Crown Height` 120), the temple slots' prism turned about Y; temple slots kept (user).
- 45 cones (user: narrow them, trade FOV):
  - Vision Out 50 → 35 barely changed the look and out FOV stayed 61. The side channel was the gap between the Brow and Cheek blobs in the eye band, opened through to the face by the shell, not the cone;
  - Vision In 0 put the muzzle side on the down sight line (down 5-12°), so it went back to 4;
  - `CTL_Temple_L/R` blobs (new Control curves, > 55° off forward from the eye) close the channel. Out FOV is now exactly 45, the minimum.
- Weight 279 g. Wall 1.8 measured 248 g but 0.53% thin (limit 0.5%). The user raised the cap to **280 g** and kept Wall 2.0.
- `checks.py` now also checks the crown slot and the palate floor; a negative test of each fails as it should.
- Wrap:
  - nothing to promote (43-45 were built in `head_geo.py` and `checks.py` as they went); `build_all` over MCP reproduces it, with all 50 Control curves kept;
  - `just` recipes ran on the Mac through Blender's Python (`subprocess.Popen` with `stdin=DEVNULL`);
  - bambi's first check blocked on "not watertight" (0 cm³), although Blender saw a manifold mesh. Merging the STL by position found 104 edges used by 4 faces (Manifold boolean pinches: distinct vertices at identical positions) and 8 zero-area triangles. Sliver n-gons also triangulated into duplicate triangles.
  - New `kit.mesh.print_safe` runs in `bake_print`: dissolve degenerates, nudge pinched vertices 0.01 mm into their own solid, triangulate BEAUTY, drop duplicate triangles and fill the holes. Result: every STL edge shared by exactly 2 triangles.

## Outcome
- Final, after step 46: `build_all` ok, one closed piece, 0 non-manifold, **274 g** (cap 280), wall p0.5 1.65 / median 2.0, FOV 45/33/15, temple and crown slots open with bridges, palate present. **223.1 × 158.4 × 240.9 mm**, 933k triangles. At the first wrap: 279 g, 255.0 mm tall.
- `blend check --collection Print`: 2 degenerate triangles of 933k (collinear slivers). Accepted: bambi reads the pack STL as watertight.
- Exports, `render.png`, the gallery tile and `out/views/*` were re-rendered after step 46. `blend print-results`: no recommendations; the latest slice is `sli-20261030-03` (12 h 12 m, 306.6 g, the current pack).
- Bambu Studio warned about floating parts. All 12 islands bambi lists (2–15 mm², z 1–155) have tree-support extrusions under them in the G-code, so the warning was left as is.
- First pack (before step 46), 219.9 cm³, back-down 223 × 255 × 158. bambi blocked on supports: 73 ledges and flat ceilings 0.2–0.8 mm above the bed. Remaining warnings: walls < 0.8 mm at three heights (~1.5 mm² each) and a tall footprint (h/√A 5.1).
- Speckle: model `cerberus-snarl` (`b27f7e3343`, project `de2b7457ae`), publishing `Print/Mask_Print`. Version `e29f9c01df` was step 45; **`5599e1c194`** is step 46, the smaller horns. `speckle.publish` defaults to Model, which is empty in print mode, so pass `objects=[Mask_Print]`. The ~940k-triangle send runs past the 30 s MCP timeout, so read the id from `driver_namespace` afterwards.
- Still open on the side: the sight window itself and the flat inner cone face beside the muzzle. The down sight needs them.
- Out FOV sits exactly on its 45° limit: moving the temple blobs forward will fail the check.
- Print prep (after the wrap):
  - The spec's `supports = "auto"` kept the profile's supports-off, which was the block. It's now `build-plate`.
  - At 255 of 256, Bambu's arrange refused the part. With arrange off, the CLI sliced it, but Bambu Studio's upload flagged G-code beyond the plate.
  - `print-pack` now centres a layout that fits the bed.
  - **Step 46**: horns 0.88x about the root and 0.9x radius, tips +160 → +147, height span 255.0 → 240.9 mm. `build_all` ok: 274 g, wall p0.5 1.65, FOV 45/33/15, slots open, palate present.
  - Slice: `insignia_petg` in AMS slot 3, tree supports on the build plate only, 4 mm outer brim, arrange off. 12 h 12 m, 306.6 g.
  - Measured from the G-code, every print feature sits inside X 15.7–241.6 / Y 5.8–246.6, with nothing in the 18 × 28 corner.
  - Opened in Bambu Studio for a cloud send.

## Next
- Send from Bambu Studio (Print plate, filament mapped to AMS slot 3), then `/skill:print-log` with the outcome.
- Wear test the strap harness (temple + crown) on the first print.
- Add-on upgrade: `just addon` (protocol 13 → 15) so `look` works again.
