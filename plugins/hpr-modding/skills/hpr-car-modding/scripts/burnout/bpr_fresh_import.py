"""blender -b --python bpr_fresh_import.py -- <VEH_x_GR.BIN> <VEH_x_AT.BIN> <WHE_x_GR.BNDL> <out.blend>"""
import bpy, sys, collections
gr, at, whe, out = sys.argv[sys.argv.index('--') + 1:]
print('IMP GR', bpy.ops.import_bpr.data(filepath=gr, resource_version='OPT_A', resource_type='OPT_B', is_bundle=True, clear_scene=True))
print('IMP AT', bpy.ops.import_bpr.data(filepath=at, resource_version='OPT_A', resource_type='OPT_E', is_bundle=True, clear_scene=False))
print('IMP WHE', bpy.ops.import_bpr.data(filepath=whe, resource_version='OPT_A', resource_type='OPT_C', is_bundle=True, clear_scene=False))
for c in bpy.data.collections:
    print('IMP COLL %-34s rt=%-24s %s' % (c.name, c.get('resource_type'), dict(collections.Counter(o.type for o in c.objects))))
bpy.ops.wm.save_as_mainfile(filepath=out); print('IMP SAVED', out)
