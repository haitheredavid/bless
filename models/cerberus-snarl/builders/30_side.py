# The side heads (side_geo.py has the poses, node group and hosts).
#   Control/CTL_Side  CTL_SidePose_L/R (empties) and CTL_Neck_L/R (blob curves), created if missing
#   Model/SideHead_L/R  GN_Snarl_SideHead: posed centre-head blobs + neck + clip plate, solid
# build_all applies params.toml afterwards.
import importlib
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import head_geo
import side_geo
from kit import materials

importlib.reload(head_geo)
importlib.reload(side_geo)

hosts = side_geo.side_hosts(side_geo.side_controls())
bone = bpy.data.materials.get("Bone") or materials.principled("Bone", "#d9d3c7")
for obj in hosts.values():
    materials.assign(obj, bone)
