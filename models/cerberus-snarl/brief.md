---
created: 2026-10-30
---
# cerberus-snarl

## Intent
A clean-start side study for the `cerberus-mask` center head: restyle the mask toward the snarling demon-dog heads of the "Cerberus Statue STL" Etsy listing (4395858495; images in `refs/cerberus-mask/etsy/`, gitignored). What works here feeds back into `cerberus-mask`; this model is not printed on its own.

Style read from the reference (fleshed head, not a skull):
- heavy, furrowed scowl brow that overhangs deep-set, narrow, slanted eyes;
- horns rising from the brow corners, sweeping up and back then curling in at the tips;
- long, wedge-shaped wolf muzzle, top line nearly straight from brow to nose;
- snarl: wrinkled nose bridge, lifted upper lip with flews, bared fangs, jaw open;
- broad cheeks and a shaggy mane framing the head; pointed ears behind the horns.

## Requirements
- Same wearer frame as `cerberus-mask`: mm, wearer looks toward -Y, Z up, midline x=0, pupils at z=420, IPD 63 mm.
- Printed back-down on the P1S: the head's height is the print's Y span. Keep it at or under ~245 mm. The horn tips set it: 255 mm failed Bambu Studio's upload edge check, and 241 mm passes.
- Half mask (mouth free): the snarling upper jaw sits over the wearer's nose and mouth, and the cheeks enclose the lower face down to one continuous edge at the lip line (z −68). The muzzle has a closed floor (palate, one wall thick on the lip line) forward of y −45, clear of the face, so the fangs root in it; behind that the bottom is open for the chin and mouth. The lower jaw is optional (`Full Mask`).
- Eye openings ≥ 34 × 22 mm on the pupils, inside the deep-set sockets. FOV per eye ≥ 45° out, **30° down**, ≥ 12° up. Down was relaxed from cerberus-mask's 60° on 2026-10-30: 60 → 40 to keep the snout, then 40 → 30 so the cheeks merge into the muzzle. The wearer tilts the head to look down.
- Mask ≤ **280 g** (200 → 260 on 2026-10-30 for the enclosed lower face, → 280 for the palate, crown slot and temples). Wall 2.0 mm nominal (lighter and quicker to print than 2.4), ≥ 1.6 everywhere (Min Wall trim pass + measured). Fits the 256 mm P1S bed per part (was ≤ 250; relaxed 2026-10-30 when back-down was chosen). The whole mask is 223 × 158 × 255 mm and prints in one piece **back-down** (the planar Mask Back cut on the bed, face up): 223 × 255 footprint, 158 tall, 1 mm to spare. If bambi refuses it for the exclusion zones, fall back to upright (255 tall) or split at the brow.
- No side gaps beyond the sight: temple blobs close the eye band between brow and cheek behind the eye, outside the 45° out sight. The sight window and the flat inner cone face beside the muzzle stay; the down sight needs them.
- Strap harness for a 25 mm strap, slots 25 × 4 mm with an 8 mm bridge to Mask Back; the strap goes in through the slot and out the open back:
  - temple slot a side in the upper lobe, 60 mm above the pupils (the cheek lobe sits over the ear), for the strap round the back of the head;
  - crown slot on the midline through the dome top (120 above the pupils), for the over-the-head strap that stops the muzzle tipping.
- **Side heads** (added 2026-10-30, head only and glued on since 2026-10-31): two small solid heads (slicer-filled) that share the centre head's blobs at `Side Scale` 0.35, without wearer features. They are glued with epoxy to the mask's side lobes, turned 70° out, with their backs carved into a saddle that fits the lobe. Requirements: the saddle stays clear of the temple strap slot; the heads don't cut the outward sight; **each print takes ≤ 2 h on the P1S** (the user's cap). The earlier necked clip-plate version (about 7.5 h each) is `[variants.necked]`.

## Plan
Same technique as `cerberus-mask` (SDF blob union in Geometry Nodes, curve radius = thickness), started fresh:
1. Head blockout as fleshed blob curves in `Control` (skull mass, brow ridge, muzzle wedge, cheeks, horns, ears), judged against the reference.
2. Snarl detail: nose wrinkles, lip flews, fangs; sockets and eye openings as cutters.
3. Shell around a face proxy (append `cerberus-mask` HeadProxy) and compare against the current mask.
