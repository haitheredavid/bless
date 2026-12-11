# step 5: Human cheek tube moved inside the outline (was poking out like ears)
pts=[(5.4, 7.6, 4.8, 1.0), (6.8, 8.2, 4.2, 1.1), (7.8, 9.2, 3.2, 0.8)]
cu=bpy.data.objects['CTL_Human_Cheek'].data
for bp,p in zip(cu.splines[0].bezier_points, pts):
    bp.co=p[:3]; bp.radius=p[3]
    bp.handle_left_type=bp.handle_right_type='AUTO'
