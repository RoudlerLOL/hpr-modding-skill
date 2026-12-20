"""blender -b <car.blend> --python export_only.py -- <out_dir>
Export with the HPR exporter exactly as the user's IDs are. No ID generation, the .blend is not saved."""
import bpy, sys, os
out = sys.argv[sys.argv.index('--') + 1]
FX = 'fx' in sys.argv[sys.argv.index('--') + 2:]   # 'fx': export the .blend's own effect locators. Without it the exporter
os.makedirs(out, exist_ok=True)                     # skips the hidden <slot>_Effects collection and the effects stay vanilla.
if FX:
    for top in bpy.context.view_layer.layer_collection.children:
        for lc in top.children:
            if lc.name.endswith('_Effects'):
                lc.exclude = False; lc.hide_viewport = False
                print('EXP effects collection made visible:', lc.name, len(lc.collection.all_objects), 'objects')
for c in bpy.context.scene.collection.children:
    lc = bpy.context.view_layer.layer_collection.children.get(c.name)
    print('EXP top', c.name, c.get('resource_type'), 'hidden', lc.hide_viewport, 'excluded', lc.exclude)
r = bpy.ops.export_nfshpr.data(filepath=out + os.sep, pack_bundle_file=True, copy_uv_layer=True, ignore_hidden_meshes=True, debug_shared_not_found=True)
print('EXP RESULT', r)
