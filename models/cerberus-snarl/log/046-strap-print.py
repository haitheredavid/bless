# step 46: Smaller horns for the print: CTL_Horn_L/R rebuilt from HEAD Horn, 0.88x about the root and 0.9x radius; tips +160 -> +147, back-down Y span 255.0 -> 240.9 (255 of 256 failed Bambu's upload edge check). 274 g, FOV 45/33/15
# step 46: Smaller horns for the print: CTL_Horn_L/R rebuilt from HEAD["Horn"], scaled 0.88x about the root and 0.9x radius; the tips set the back-down Y span (255 of 256 failed Bambu's upload edge check)
import bpy, sys, importlib
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
ROOT = "/Users/david/projects/bless"
for p in (f"{ROOT}/lib", f"{ROOT}/models/cerberus-snarl/builders"):
    if p not in sys.path:
        sys.path.insert(0, p)
import head_geo
importlib.reload(head_geo)
coll = bpy.data.collections["CTL_Head"]
mirror, pts = head_geo.HEAD["Horn"]
head_geo.blob("CTL_Horn_L", coll, pts, replace=True)
head_geo.blob("CTL_Horn_R", coll, [(-x, y, z, r) for x, y, z, r in pts], replace=True)
print({o.name: round(max(bp.co.z for bp in o.data.splines[0].bezier_points), 1) for o in coll.objects if "Horn" in o.name})
