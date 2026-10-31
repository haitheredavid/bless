# step 21: Side heads match the center: lip flews + two-lobe nose + outward nostrils on the side Snout, thicker mandibles/jaw floor (cantilevered open jaws), fang tips >= 2 mm, dome tapers to the back (no ball read; mask unchanged, clipped at Mask Back); Body 1 piece
# step 21: side heads match the center - lip flews, two-lobe nose, outward nostrils;
# thicker mandibles/jaw floor, fang tips >= 2 mm; dome tapers to the back (no ball read)
# (builders/blob_geo.py HEAD["Snout"/"Jaw"/"CutsSnout"/"Cranium"])
import importlib
import sys

import bpy

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
sys.path.insert(0, bpy.path.abspath("//builders"))
import blob_geo

importlib.reload(blob_geo)
# CTL_Head_Nose became a mirrored pair (_L/_R): drop the single curve it replaces
old = bpy.data.objects.get("CTL_Head_Nose")
if old is not None:
    data = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    bpy.data.curves.remove(data)
blob_geo.head_controls()
