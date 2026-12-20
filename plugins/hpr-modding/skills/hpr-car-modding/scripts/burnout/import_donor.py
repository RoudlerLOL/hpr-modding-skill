"""blender -b --python import_donor.py -- <VEH_xxx_MS.BIN> <out.blend>"""
import bpy, sys
src, out = sys.argv[sys.argv.index('--') + 1:]
r = bpy.ops.import_nfshp.data(filepath=src, resource_version='OPT_A', resource_type='OPT_B', is_bundle=True, clear_scene=True)
print('DONOR import', r, 'objects', len(bpy.data.objects), 'materials', len(bpy.data.materials))
bpy.ops.wm.save_as_mainfile(filepath=out)
print('DONOR saved', out)
