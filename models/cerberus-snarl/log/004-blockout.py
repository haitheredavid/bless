# step 4: Blend parts into one mass instead of balloons
import bpy, time
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
from kit import gn
mod = bpy.data.objects["Head"].modifiers["Head"]
gn.set_input(mod, "Head Fillet", 14)
gn.set_input(mod, "Head Smooth", 3)
t0=time.time(); bpy.context.view_layer.update()
ev = bpy.data.objects["Head"].evaluated_get(bpy.context.evaluated_depsgraph_get())
print({"faces": len(ev.data.polygons), "s": round(time.time()-t0,1), "inputs": gn.inputs(mod)})
