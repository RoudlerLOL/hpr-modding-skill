import bpy, sys, os
out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
for c in bpy.context.scene.collection.children:
    lc = bpy.context.view_layer.layer_collection.children.get(c.name)
    print('EXP main collection', c.name, c.get('resource_type'), 'hidden', lc.hide_viewport, 'excluded', lc.exclude)
r = bpy.ops.export_nfshpr.data(filepath=out + os.sep, pack_bundle_file=True)
print('EXP RESULT', r)
