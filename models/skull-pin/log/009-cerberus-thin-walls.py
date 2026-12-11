# step 9: bambi plan wall<0.8: Cerberus Socket Scale 1.3, zygoma moved inside the outline, nostrils smaller and inward (septum ~1 mm)
pts=[(8.6, -13, 3.6, 1.1), (10.2, -8, 3.8, 1.3), (8.8, -3.5, 3.2, 1.0)]
cu=bpy.data.objects['CTL_Cerberus_Zygoma'].data
for bp,p in zip(cu.splines[0].bezier_points, pts):
    bp.co=p[:3]; bp.radius=p[3]; bp.handle_left_type=bp.handle_right_type='AUTO'
import math
cx,cy,rx,ry=1.3,25.0,0.6,1.0
cu=bpy.data.objects['CTL_Cerberus_Nostril'].data
for k,bp in enumerate(cu.splines[0].bezier_points):
    bp.co=(cx+rx*math.cos(k*math.pi/2), cy+ry*math.sin(k*math.pi/2), 0); bp.handle_left_type=bp.handle_right_type='AUTO'
