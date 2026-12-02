import bpy, sys
argv=sys.argv[sys.argv.index('--')+1:]
src, out = argv
bpy.ops.import_nfshp.data(filepath=src, resource_version='OPT_A', resource_type='OPT_B', is_bundle=True, clear_scene=True, random_color=False)
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, 'objects', len(bpy.data.objects), 'materials', len(bpy.data.materials))
