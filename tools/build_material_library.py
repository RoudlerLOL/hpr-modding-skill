"""Maintainer tool (users don't need it): build references/materials/hpr_materials.blend from the reference blends.
Usage: blender -b --factory-startup --python build_material_library.py -- <huracan.blend> <chiron.blend> <presets.json> <out.blend> <one1.blend>
(one1.blend = an import of the user's Koenigsegg One:1 mod, VEH_172279_MS.BIN, with bl_import.py)
Each preset role becomes one material named HPR_<role>: the reference material's full node tree and HPR properties,
plus the preset's 'set' overrides. Car-specific textures are removed (their sampler nodes stay, empty). Game-library
textures stay as references by name only (no file paths, no pixels), so the file holds no game or mod assets."""
import bpy, json, sys

hur, chi, presets_path, out, one1 = sys.argv[sys.argv.index('--') + 1:][:5]
presets = json.load(open(presets_path, encoding='utf-8')); presets.pop('_about', None)
SRC = {'huracan_performante': hur, 'chiron_super_sport': chi, 'koenigsegg_one1': one1}

made = set()
for role, p in presets.items():
    with bpy.data.libraries.load(SRC[p['source']], link=False) as (df, dt):
        dt.materials = [p['material']]
    src = dt.materials[0]
    m = src.copy(); m.name = 'HPR_' + role
    m['hpr_preset'] = role; m['hpr_preset_source'] = '%s %s' % (p['source'], p['material'])
    for k, v in p.get('set', {}).items():
        m[k] = v
    def lib_image(name):                             # one datablock per library texture, no .001 copies
        im = bpy.data.images.get(name)
        if im is None:
            im = bpy.data.images.new(name, 4, 4); im.source = 'FILE'
        if im.packed_file: im.unpack(method='REMOVE')
        im['is_shared_asset'] = True; im.filepath = name + '.dds'   # resolved against the user's game library when applied
        return im
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None:
            im = n.image
            if im.get('is_shared_asset'):
                n.image = lib_image(im.name.split('.')[0])
            else:
                n.image = None                       # car-specific texture: the user's car supplies its own
    for slot, name in p.get('set_textures', {}).items():
        m.node_tree.nodes[slot].image = lib_image(name)
    m.use_fake_user = True
    print('LIB', m.name, m.get('shader_type'), [(n.name, n.image.name if n.image else None) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'])

for im in list(bpy.data.images):
    if '.' in im.name and im.name.split('.')[-1].isdigit(): bpy.data.images.remove(im)
mats = {m for m in bpy.data.materials if m.name.startswith('HPR_')}
bpy.data.libraries.write(out, mats, fake_user=True, compress=True)
print('LIB wrote', out, len(mats), 'materials')
