# step 1: Ref: append HeadProxy (+ Ref Ghost) from cerberus-mask for the wearer frame
import bpy

assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
SRC = bpy.path.abspath("//../cerberus-mask/model.blend")
ref = bpy.data.collections["Ref"]
proxy = bpy.data.objects.get("HeadProxy")
if proxy is None:
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.objects = ["HeadProxy"]
    proxy = dst.objects[0]
    ref.objects.link(proxy)
proxy.modifiers.clear()
proxy.hide_select = True
bb = [proxy.matrix_world @ __import__("mathutils").Vector(c) for c in proxy.bound_box]
print({
    "proxy": proxy.name,
    "faces": len(proxy.data.polygons),
    "min": [round(min(v[i] for v in bb)) for i in range(3)],
    "max": [round(max(v[i] for v in bb)) for i in range(3)],
    "mat": [m.name for m in proxy.data.materials],
})
