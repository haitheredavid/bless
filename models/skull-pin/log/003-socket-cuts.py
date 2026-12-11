# step 3: SDF difference cuts from CTL_<Skull>_Cuts (mirrored, floor at Cut Floor): eye sockets, nostrils, human nasal cavity
for i,s in enumerate(['Cerberus','Ram','Raven','Human']):
    bpy.data.collections[f'CTL_{s}_Cuts'].instance_offset=((i-1.5)*35.0,0,0)
exec(open(bpy.path.abspath('//builders/build_all.py')).read(), {'__name__': 'build_all'})
