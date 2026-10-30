# step 45: Close the eye-level side channel (user: boolean voids): CTL_Temple_L/R blobs bridge Brow and Cheek behind the eye (>55 deg off forward, outside the out sight), Vision Out 50->35. The channel was the blobs' gap, not the cone (out FOV stayed 61 at 35); Vision In 0 was tried and reverted (down FOV 5-12). FOV 45/33/15, 279 g (over 260)
import bpy, sys, importlib
assert bpy.data.filepath.endswith("models/cerberus-snarl/model.blend"), bpy.data.filepath
ROOT = "/Users/david/projects/bless"
for p in (f"{ROOT}/lib", f"{ROOT}/models/cerberus-snarl/builders"):
    if p not in sys.path:
        sys.path.insert(0, p)
import head_geo
importlib.reload(head_geo)
from kit import params
head_geo.head_controls()  # creates only the missing CTL_Temple_L/R in CTL_Head
params.apply("base")       # Vision Out 35, Vision In 4
head_geo.show("head")
print({"temple": [o.name for o in bpy.data.collections["CTL_Head"].objects if "Temple" in o.name]})
