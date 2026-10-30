# Ref head proxy: the generic bust cerberus-mask is fitted to (pupils at z=420, bust on
# z=0), copied in once so this model shares the wearer frame. Ref is user-owned: appended
# only if missing, never replaced; cerberus-mask's builders own its shape.
import bpy
from kit import scene

SRC = bpy.path.abspath("//../cerberus-mask/model.blend")

proxy = bpy.data.objects.get("HeadProxy")
if proxy is None:
    with bpy.data.libraries.load(SRC, link=False) as (src, dst):
        dst.objects = ["HeadProxy"]
    proxy = dst.objects[0]
    proxy.modifiers.clear()  # baked mesh + its Ref Ghost material
    scene.link(proxy, scene.collection(scene.REF))
    print("10_proxy: appended HeadProxy from cerberus-mask")
proxy.hide_select = True
assert proxy.data.polygons, "HeadProxy is empty"
