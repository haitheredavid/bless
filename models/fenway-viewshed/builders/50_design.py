# Design option A: DSN_Massing_A on Control/CTL_Site_A (move or reshape it; the massing
# follows and re-snaps to the ground). Height from params.toml "DSN_Massing_A/Height".
import bpy
import vs
from kit import control, gn

new = bpy.data.objects.get("CTL_Site_A") is None
site = control.ensure("CTL_Site_A", lambda n: control.rect(n, 40, 60))
if new:
    site.location = (100, 100, 0)
host = vs.follow(gn.host("DSN_Massing_A", vs.layer("DSN_OptionA")), site)
gn.modifier(
    host, vs.massing(), Footprint=site, Ground=vs.ground(), Material=vs.mat("VS_Design")
)
