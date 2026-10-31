# step 20: Mask resolution: Mask/Voxel Size 0.8 (Fillet 30, Smooth 7; preview/chunky variants override), face-proxy SDF band sized from Face Clear, measured-wall check in checks.py (fail if >0.5% of samples < 1.6 mm); 0.8 mm: 140 g, wall p0.5 1.89 / median 2.59, FOV up 13
# step 20: mask resolution - Mask/Voxel Size 0.8 (Fillet 30, Smooth 7), face-proxy band
# sized from Face Clear (builders/blob_geo.py mask_group), measured wall in checks.py
import bpy
from kit import params

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
bpy.app.driver_namespace["cm_run"]("20_heads.py")  # mask group: proxy band from Face Clear
r = params.apply("base")
print("missing", params.missing(), "unused", r["unused"])
