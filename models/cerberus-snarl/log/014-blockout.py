# step 14: Wall 2.0 (>= 1.6; lighter, quicker print), Jaw Line -35: 212 g
import bpy
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import gn
mod = bpy.data.objects["Mask"].modifiers["Mask"]
gn.set_input(mod, "Wall", 2.0)
gn.set_input(mod, "Jaw Line", -35.0)
print(gn.inputs(mod))
