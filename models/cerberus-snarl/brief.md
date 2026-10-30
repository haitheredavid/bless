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
- Half mask (mouth free): the snarling upper jaw sits over the wearer's nose and mouth, and the cheeks enclose the lower face down to one continuous edge at the lip line (z −68). The bottom is open; the lower jaw is optional (`Full Mask`).
- Eye openings ≥ 34 × 22 mm on the pupils, inside the deep-set sockets. FOV per eye ≥ 45° out, **30° down**, ≥ 12° up. Down was relaxed from cerberus-mask's 60° on 2026-10-30: 60 → 40 to keep the snout, then 40 → 30 so the cheeks merge into the muzzle. The wearer tilts the head to look down.
- Mask ≤ **260 g** (raised from 200 on 2026-10-30 for the enclosed lower face). Wall 2.0 mm nominal (lighter and quicker to print than 2.4), ≥ 1.6 everywhere (Min Wall trim pass + measured). ≤ 250 mm bed footprint per part; the whole mask is 223 × 158 × 255 mm (upright that's within the P1S's 256 mm build height, barely).

## Plan
Same technique as `cerberus-mask` (SDF blob union in Geometry Nodes, curve radius = thickness), started fresh:
1. Head blockout as fleshed blob curves in `Control` (skull mass, brow ridge, muzzle wedge, cheeks, horns, ears), judged against the reference.
2. Snarl detail: nose wrinkles, lip flews, fangs; sockets and eye openings as cutters.
3. Shell around a face proxy (append `cerberus-mask` HeadProxy) and compare against the current mask.
