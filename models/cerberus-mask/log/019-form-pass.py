# step 19: Ear cups (supersedes step 18's rim+web, which hollowed into prongs in the mask shell): broad forward ears clear of Mask Back, scooped by CutsEars cutters tagged carve - the mask subtracts carve before shelling so the wall follows the cup; side heads get the same cups; thin-wall samples 0.12%
# step 19: ear cups - broad forward ears (clear of Mask Back) scooped by CutsEars carve
# cutters; the mask subtracts `carve` before shelling, so its wall follows the cup
# (builders/blob_geo.py HEAD["Ears"/"CutsEars"], rig_group sized_ears, mask_group stage 1)
import bpy
from kit import params

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
bpy.app.driver_namespace["cm_run"]("20_heads.py")  # new HEAD part + rig/mask groups
r = params.apply("base")
print("missing", params.missing(), "unused", r["unused"])
print(sorted(o.name for o in bpy.data.collections["CTL_Head_CutsEars"].objects))
