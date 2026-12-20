"""blender -b --python verify_export.py -- <VEH_x_MS.BIN>: re-import an exported car and report shaders, paint UV3 range, normals."""
import bpy, sys, collections
src = sys.argv[sys.argv.index('--') + 1]
r = bpy.ops.import_nfshp.data(filepath=src, resource_version='OPT_A', resource_type='OPT_B', is_bundle=True, clear_scene=True)
print('VER import', r, 'objects', len(bpy.data.objects))
sh = collections.Counter()
for m in bpy.data.materials:
    if m.users and m.get('shader_type'): sh[m['shader_type']] += 1
print('VER shaders', dict(sh))
bad = [s for s in sh if any(w in s for w in ('EnvMapped', 'CarGuts', 'Chrome_Damaged', 'PlasticMatt', 'Window_Textured', 'Wrap'))]
print('VER burnout-or-wrap shaders:', bad)
for o in bpy.data.objects:
    if o.type != 'MESH' or o.get('renderable_index') != 0: continue
    rt = o.users_collection[0].get('resource_type') if o.users_collection else None
    if rt not in ('GraphicsSpec', 'WheelGraphicsSpec'): continue
    me = o.data
    for mi, m in enumerate(me.materials):
        if not m or 'PaintGloss' not in str(m.get('shader_type', '')): continue
        if 'UV3Map' not in me.uv_layers: print('VER', o.name, m.name, 'NO UV3'); continue
        uv = me.uv_layers['UV3Map'].data
        vals = [uv[i].uv for p in me.polygons if p.material_index == mi for i in p.loop_indices]
        tx = [(n.name, n.image.name, tuple(n.image.size)) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.name == 'DiffuseTextureSampler']
        print('VER paint %s %s faces=%d UV3 u %.3f..%.3f v %.3f..%.3f diffuse=%s' % (o.name, m['shader_type'], sum(1 for p in me.polygons if p.material_index == mi),
              min(x[0] for x in vals), max(x[0] for x in vals), min(x[1] for x in vals), max(x[1] for x in vals), tx))
    if rt == 'GraphicsSpec': print('VER mesh', o.name, 'faces', len(me.polygons), 'materials', len(me.materials))
