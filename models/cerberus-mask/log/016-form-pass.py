# step 16: Wedge muzzle: upper-lip flews widen the center muzzle at the lip line (under the vision cones), two-lobe nose pad wider than tall, nostrils angled outward; mask 175 g, FOV unchanged
# step 16: wedge muzzle - upper-lip flews, two-lobe nose pad, outward nostrils
# (defaults in builders/blob_geo.py HEAD["CenterSnout"/"CenterCutsSnout"])
import importlib
import sys

import bpy

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
sys.path.insert(0, bpy.path.abspath("//builders"))
import blob_geo

importlib.reload(blob_geo)

# CTL_Center_Nose became a mirrored pair (_L/_R): drop the single curve it replaces
old = bpy.data.objects.get("CTL_Center_Nose")
if old is not None:
    data = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.curves.remove(data)
# the nostrils carried a stale stamp (shape == the old default, not a hand edit): take the new one
name, pts, mirror = blob_geo.HEAD["CenterCutsSnout"][0]
blob_geo.blob(name, bpy.data.collections["CTL_Head_CenterCutsSnout"], pts, mirror, replace=True)
blob_geo.head_controls()
print(sorted(o.name for o in bpy.data.collections["CTL_Head_CenterSnout"].objects))
