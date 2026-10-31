# step 22: Neck character (collar necks): ruff of 9 tapered tufts ringing the neck just below the skull, flowing down-back (CTL_Head_Ruff; at 30 mm down they were buried in the dome, moved to 70), spine ridge along the back of the neck from the neck curve (offset 0.8 x radius, RIDGE_R 8); Body +80 cm3, 1 piece
# step 22: neck character - ruff of tapered tufts ringing the top of each collar neck
# (HEAD["Ruff"], side heads only) and a spine ridge along the back of the neck (rig_group
# side_head: the neck curve offset by 0.8 x its radius, RIDGE_R)
import bpy
from kit import params

assert bpy.data.filepath.endswith("models/cerberus-mask/model.blend"), bpy.data.filepath
bpy.app.driver_namespace["cm_run"]("20_heads.py")  # new HEAD part + rig group
r = params.apply("base")
print("missing", params.missing(), "unused", r["unused"])
print(sorted(o.name for o in bpy.data.collections["CTL_Head_Ruff"].objects))
