# SDF organic blend

Organic forms (heads, skulls, necks, creatures, wearable shells) built from Control Bezier curves whose point radius is the local thickness, unioned as one SDF and filleted where parts meet. Shells around a body proxy and cutouts (eye openings, sockets, nostrils) are SDF booleans. Use it for anything sculpted that should stay parametric and printable; sweeps and extrusions belong to `gn-patterns.md`.

## When to use
- Characters, animal heads, masks, creature props: forms that are easier to describe as "a blob here, this thick" than as profiles.
- A wearable that must clear a body: hollow shell = form minus (proxy + clearance) minus its own inside.

## Steps
1. **Blob curves in Control.** One collection per part (`Control/CTL_Head/CTL_Head_<Part>`).
   - Each curve is a Bezier through (x, y, z, radius) points in a part-local frame. The radius is the thickness: Alt+S in Edit Mode.
   - Mirrored pairs are `_L`/`_R`.
   - Create them with `blob_geo.blob(name, coll, pts, mirror_x)`. It stamps each curve with a fingerprint of its default, so untouched curves follow changed defaults and hand edits are kept, with a warning.
2. **Blob group** `GN_SDFBlob`:
   - Curve to Points (spacing = voxel/2), with the `radius` attribute as the point radius.
   - Points to SDF Grid → Grid to Mesh → **Mesh to SDF Grid (band 6)**: re-banding before the fillet.
   - SDF Grid Fillet (iterations = blend) → SDF Grid Mean (smoothing) → Grid to Mesh → Set Shade Smooth.
3. **Rig, then parts.**
   - One cheap rig group poses every part's curves into world space and **tags points** with booleans: `center` (which part they belong to), `cut` (subtract, don't add), `vision` (what the visor follows). Store Named Attribute, POINT domain.
   - Each printable part is its own object and group. It reads the rig through Object Info (ORIGINAL) and Separate Geometry by tag, then blends.
   - A part's group has only its own inputs, so an edit re-evaluates only the parts that use it.
4. **Cutters ride along.** Cutter curves (sockets, nostrils, vision cones) are joined to their head before posing, so every pose and scale moves them too. After the blend: `Difference(body SDF, cutter SDF)`, with the cutters blended at Fillet 0.
5. **Wearable shell** = `Difference(form, form offset -Wall, proxy SDF offset +Face Clear, back-clip box, cutters)`.
   - Then drop loose fragments: Mesh Island + Accumulate face area per island; delete islands under 25% of the biggest.
   - Cutters that must stay on the wearer (eye openings) are left out of the part's scale (Center Scale), so they stay on the pupils.
   - **Palate floor on a half mask:** clip the *hollow*, not the outer: `inner − box(below Lip Line + Wall, forward of Palate Back)`. The Lip Line cut then leaves a one-wall floor under the snout for the teeth to root in, and the mouth stays open behind Palate Back (keep it ~6 mm ahead of the face offset).
   - **Strap slots:** one stadium prism (convex hull of two cylinders, Gap wide, Width long) placed per slot, Bridge ahead of the back clip, subtracted in the shell DIFFERENCE **before** unioning add-ons (teeth, tufts), so they are never pierced. Temples cut along X through the upper side lobe; crown is the same prism turned 90° about Y, cutting down through the dome. The strap goes in through the slot and out the open back, round the bridge. Pick the height from a ray profile of the back edge (wall facing out, clear of the eye band, add-on roots and the ear). `_strap_slots` in cerberus-snarl's `head_geo.py`.
6. **Thin insert behind an opening** (eye grille visor):
   - Plate = proxy SDF offset by Face Clear minus by Face Clear - Thick, at a finer voxel on a clipped region of the proxy (Mesh Boolean INTERSECT, MANIFOLD).
   - Trim it to the openings grown by a glue margin with a **mesh** boolean (see Gotchas).
   - Perforate with instanced cylinders on staggered point grids (hex) via Mesh Boolean DIFFERENCE.
7. **Checks as code.** `builders/checks.py` runs after params in `build_all` and fails the build on:
   - pieces per part, with each piece's position;
   - open edges;
   - field of view raycast from the eyeball centres through every part;
   - weight per part;
   - features as rays from their params: strap slots open at the centre and both end arcs, with a solid bridge; palate floor under the snout. Negative-test each by moving the param on the modifier only (the bake stays put).
   Build headless with `just build <m>`; use `--allow-fail` to save a failing state for inspection.
8. **Sight cones carve the solid, before shelling** (`head_geo._vision_cones` in cerberus-snarl):
   - One convex hull per eye: apex at the eyeball centre (pupil x, 10 mm behind the eye plane) plus 32 rim points on a quarter-ellipse per quadrant, through the Vision Out/In/Up/Down angles. The left eye is the right eye's points mirrored, then hulled.
   - Subtract the cones from the head **before** the shell offset, so the wall follows the funnel instead of the cut opening into the hollow. The face liner (next step) stays out of them.
   - FOV then holds by construction; `checks.py` raycasts it.
9. **Face liner:** where the head comes closer to the face than Face Clear + Wall, grow it out to that offset: `INTERSECT(proxy + clear + wall, head + wall) - cones - below Jaw Line`, unioned onto the head. Otherwise the wall thins against the face at the temples and under the funnels.
10. **Detail grooves (wrinkles, furrows, nostrils) as cutters snapped to the skin.**
    - Raycast the evaluated head and put each groove centre at skin + (r - depth) **outward**. Soft U grooves: r 3.5, 1.6 mm deep.
    - Taper the end points to r < that offset, so the grooves fade out instead of ending in a deep cap.
    - Then a detail pass on the solid: cutters at 0.8 mm voxels, Difference, re-voxelise, SDF Mean ×3 with band = iterations + 6. This rounds every cut edge.
11. **Min-wall trim** (anything thinner than Min Wall goes):
    - shrink the finished shell by Min Wall / 2, grow it back by Min Wall / 2 + one finish voxel, and INTERSECT with the exact shell;
    - the exact boolean surfaces survive and only thin bits and knife edges are cut. Finish voxel < Wall - Min Wall (0.3 mm for 2.0 / 1.6).
12. **Mouth and jaw opening:** flat Z cuts through the hollow muzzle (Lip Line forward of Muzzle Start, Jaw Line behind it, both −68 for one continuous edge). A flat cut through a hollow form leaves full-wall rims and opens the underside.

## bpy
```python
# models/cerberus-mask/builders/blob_geo.py has the full set; the core of GN_SDFBlob:
pts = gn.node(t, "GeometryNodeCurveToPoints", props={"mode": "LENGTH"})          # Length = voxel/2
rad = gn.node(t, "GeometryNodeInputNamedAttribute", props={"data_type": "FLOAT"}, Name="radius")
sdf = gn.node(t, "GeometryNodePointsToSDFGrid")                                   # Points, Radius, Voxel Size
raw = gn.node(t, "GeometryNodeGridToMesh")                                        # re-band: mesh ...
band = gn.node(t, "GeometryNodeMeshToSDFGrid", Band_Width=6)                      # ... back to SDF
fil = gn.node(t, "GeometryNodeSDFGridFillet")                                     # now safe to fillet
```

## Gotchas
- **Points to SDF Grid leaves a band too thin for Fillet/Mean.** They tore the mesh: 8.9k non-manifold edges and 165 islands on a head. Offset(+r)/Offset(-r) closing tears too. Fix: Grid to Mesh → Mesh to SDF Grid (band 6) before filleting. This costs ~0.2 s at 3 mm voxels.
- **SDF Grid Boolean INTERSECT of a thin plate with a big region returned half the region** (565 cm³ instead of 3). Do that trim as a Mesh Boolean (MANIFOLD) on closed meshes.
- **SDF offsets must stay inside the narrow band.** Offsetting by 6-8 mm needs Band Width ≥ offset/voxel (24 at 0.5 mm voxels).
- **Thin parts need a stronger blend.** Ears, mandibles and fangs at radius 7-12 mm read as separate rods at Fillet 4; Fillet 12 / Smooth 3 at 2 mm voxels melts them, at ~0.8 s per evaluation.
- **Wall vs voxel.** A 2.4 mm wall at 2 mm voxels is about one voxel: torn edges at cuts and spikes in nostrils. Use voxels ≤ Wall/3 for the shell part.
- **Cutters vs hollow parts.** A cone whose edge passes inside a hollow tube cuts its 2.4 mm wall apart, and the part comes loose (the cerberus muzzle, twice). Keep cutter edges clear of bridges by more than the wall, and anchor bridges inside solid mass (the brow) rather than near the face cut.
- **Cutters vs view.** Bone arches under the pupil block the downward view (30° instead of 60°). Frame openings above and at the outer-lower corner only; leave the orbit open toward the temple (as on a real canine skull).
- **Thin tips under one voxel** (a fang tip at 1.2 mm × 0.8 scale) come out as 6-face islands. Drop fragments in every part, not just the shell.
- **Mesh Boolean MANIFOLD returned nothing** when its input was empty because the proxy object had lost its geometry upstream. An empty operand looks like a solver failure: probe the inputs first.
- **Object Info on an object in a hidden collection** evaluates to nothing. A rig in Work must stay visible (`20_heads.py` re-shows Work).
- **Mesh Boolean INTERSECT and UNION read only the multi-input `Mesh 2`;** `Mesh 1` is disabled and linking to it is ignored. A cavity "inner ∩ box" came out as the whole box. Link every operand to Mesh 2 (`_bool` in cerberus-snarl's `head_geo.py`).
- **SDF Grid Mean on a thin shell erases it.** Mid-opening, a 2 mm wall is a 0.4 mm core, and the mean left only the horns. Mean only solids, with band ≥ iterations + 6: 6 iterations in the default 6-voxel band tore holes.
- **Re-meshing the whole shell leaves voxel terraces** on big flat cuts (ridges every voxel/tan θ: about 7 mm for a plane 4° off-axis at 0.5 mm). Trim with the opened volume instead (step 11). A margin under one voxel let the terraces cut grooves.
- **Opening core under one voxel → holes.** Wall 2.0 with Min Wall 1.6 leaves a 0.4 mm core; at 0.5 mm finish voxels it broke up and the trim punched holes along grooves. Finish voxel 0.3 fixed it.
- **Pyramid sight cones leave flat boards** on the muzzle and cheeks. Elliptical rims curve the carved faces and keep more cheek at the diagonals, with the same axis angles.
- **Down sight vs snout** (FOV measured in the eye's own plane):
  - 60° down needs nothing in front of and below the eye, so it guts any muzzle;
  - at 40° the cheeks are boxes beside a slot;
  - at 30° they merge into the muzzle.
  - Snout width ahead of the eyes is capped at about pupil x − d·tan(Vision In) (±21-29 mm).
- **A cavity swept down by stepped copies tore the lower muzzle sides:** below its widest point the copy passes out through the curving outer skin. Use flat cuts (step 12).
- **Webs between the inner cavity and the face cavity** (1.2-1.6 mm, where they nearly meet) are fixed by the min-wall trim at Min Wall. Removing "within Wall/2 of both" left new knife edges.
- **Groove centre offset sign:** inward vs outward along the ray decides between a 1.9 mm groove and a 2.9 mm slot that thins the wall.
- **Wall check by vertex-normal rays reads thin at creases** (the averaged normal exits through the next face). Skip vertices whose faces turn > 20° off the normal, and report how many were skipped.
- **A side gap beside the sight opening may not be the cone.** Narrowing Vision Out 50 → 35 left the eye-level channel and out FOV 61° unchanged: the gap was between the Brow and Cheek blobs in the kept-clear eye band, opened through to the face by the shell. If the out FOV is wider than the cone, add mass: a temple blob bridging brow and cheek, > 55° off forward from the eyeball, closes it, and the cone still owns the sight (out FOV then 45).
- **Vision In 0 puts the snout side on the down-sight line** (down FOV 33 → 5-12°: the down rays graze the flat inner face). Keep a few degrees in (4).

## Models
- cerberus-mask (2026-10-25/26):
  - three dog heads (center half mask + two on necks from a shoulder yoke), head proxy, tagged cutters, hex-grille visor;
  - split into Rig + Mask/Body/Visor groups;
  - `checks.py` for field of view, pieces and weight.
- cerberus-snarl (2026-10-30): clean-start half mask in the Etsy demon-dog style.
  - Elliptical sight cones carved before shelling, face liner, skin-snapped soft grooves with a detail pass, min-wall trim by opening.
  - FaceOffsets cached on its own object; baked `Print/Mask_Print`. All in `builders/head_geo.py`.
  - Strap harness (temple + crown slots), palate floor, temple blobs closing the side channel; 279 g (2026-10-30 strap-print).
