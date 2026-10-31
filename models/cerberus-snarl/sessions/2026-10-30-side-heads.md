# 2026-10-30 side-heads

## Goal
Side heads: two shoulder clip-on heads, ~0.6x simplified solid-back snarl head (no wearer features), one shared head with uneven necks (left rears, right lunges), fast print (<= 4 h per head)

## Steps
<!-- `blend history cerberus-snarl` has the full step log; summarise the arc here. -->
- Choices made with the user: shoulder clip-on heads (no yoke, nothing on the mask), a smaller simplified head shared by both sides, uneven poses (left rears up and out, right lunges low and forward).
- 47: new `GN_Snarl_SideHead` (`builders/side_geo.py`). It reuses the centre head's own Control blobs (CTL_Head + Mane blended, Teeth unioned, Cuts subtracted), scaled about the pupils by `Side Scale` (curve radius too) and posed by `CTL_SidePose_L/R` empties. A `CTL_Neck_L/R` blob curve blends in, and a 60 × 100 × 5 clip plate with two 25 × 4 strap slots sits at host z=0. No sight cones, face cavity or shell: it's a **solid** the slicer fills sparsely. `Model/SideHead_L/R` sit on the HeadProxy shoulders, tilted 20° with the slope, and their local frame is the print frame (plate on the bed).
- 48: at 0.6 the left head was 256 mm tall and 930 cm³, so `Side Scale` went to **0.5**. The necks became swan arches (r 26 at the plate, 19 mid, 21 into the skull underside). Left: pupils z 385, pitch −20°, yaw +30°. Right: pupils z 335, pitch +12°, yaw −30°, forward of the shoulder.
- Promoted as it went: `builders/30_side.py` (controls, hosts, Bone material), the step-48 poses as the `SIDES` defaults, and the 10 new inputs in `params.toml`. Running the builder plus `params.apply` live reproduces the same parts; `params.missing` is empty.
- `look` still can't capture (add-on protocol 13), so views were Workbench renders through `out/look.py`, a temporary ortho camera that it removes afterwards.
- 49: the user asked for a version where the heads sit on the shoulders like armour. `GN_Snarl_SideHead` gained a `Pauldron` switch:
  - it poses the head with `CTL_PauldronPose_L/R` instead, and drops the neck and the clip plate;
  - it carves HeadProxy, grown by `Shoulder Clear` 3, out of the head's underside;
  - `[variants.pauldron]` sets Pauldron on and `Side Scale` 0.65; base stays necked.
  - The heads sit low over the shoulder caps, facing out: the left one nose up (yaw 85°, pitch −20°), the right one nose down and forward (yaw −65°, pitch 15°).
  - Gotcha: inputs added to an existing modifier come in at **0**, not at the socket default. `Shoulder Voxel Size` 0 silently turned off the carve until params set it.

## Outcome
- Two side parts, each one closed manifold piece: **L 116 × 166 × 223 mm**, **R 108 × 214 × 184 mm** in the print frame (plate down). Both fit the 256 bed. Each is 672 cm³ solid with 744 cm² of surface and ~130k triangles. Live rebuild takes ~1 s.
- Print time is **not sliced yet**. [INFERENCE] With 2 walls and lightning infill, ~110 g / ~4–4.5 h per head (mask: 306 g / 12 h). The surface area drives it, so `Side Scale` is the main knob.
- Open:
  - not baked into `Print`, so export/render/print-pack don't see the side heads yet;
  - supports are needed under the muzzle, jaw and horns when printed plate-down;
  - the eye-tunnel cutters (CTL_Eye_L/R) still carve the side heads. Check whether that reads as dark sockets or as holes;
  - the clip plate is flat (the shoulder isn't), and it hasn't been wear-tested.

- Pauldron variant (live in the saved file; `build_all` applies base, the necked version):
  - L is 187 × 134 × 107 mm, 761 cm³, 710 cm²; R is 175 × 125 × 158 mm, 889 cm³, 743 cm². Both are manifold.
  - The surface area is about the same as the necked heads, so the print time should be too [INFERENCE].
  - The carve takes out only 146 cm³ (L) and 18 cm³ (R): the heads perch on the shoulder more than they wrap it.
  - There's no attachment yet (strap or elastic under the armpit), and the underside is concave, so it needs supports or a different orientation.

## Next
- Pick necked vs pauldron. For pauldrons: sink or enlarge the heads until the carve forms a real cap over the deltoid, add strap slots for an underarm strap, and choose a print orientation.
- Then bake into Print, add `[[print.part]]` entries, `just print-pack`, and `/skill:print` to slice and confirm ≤ 4 h per head.
