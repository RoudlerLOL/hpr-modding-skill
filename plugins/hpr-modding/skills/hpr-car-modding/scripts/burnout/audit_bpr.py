"""Audit a .blend for anything that is not plain HPR vehicle data.
blender -b <file.blend> --python audit_bpr.py -- <vanilla_donor.blend> <report.txt>
Compares every custom-property key, shader_type, image and texture node name against a vanilla HPR donor
and against the HPR exporter's own shader table."""
import bpy, sys, re, os, collections
vanilla_path, out = sys.argv[sys.argv.index('--') + 1:]
EXP = os.path.join(bpy.utils.user_resource('SCRIPTS'), 'addons', 'export_hpr_models.py')
src = open(EXP, encoding='utf-8', errors='replace').read()
blk = src[src.index('def get_mShaderID'):]
blk = blk[:blk.index('\n\treturn') if '\n\treturn' in blk else 200000]
HPR_SHADERS = set(re.findall(r"'([A-Za-z0-9_]+)':\s*'[0-9A-F]{2}_[0-9A-F]{2}_[0-9A-F]{2}_[0-9A-F]{2}'", blk))
BPR_WORDS = ('EnvMapped', 'CarGuts', 'Chrome_Damaged', 'PlasticMatt', 'Window_Textured', 'Decal_Textured', 'SimpleMetal',
             'Metal_Textured', 'BodypartsSkin', 'Light_Textured', 'WheelChrome', '1Bit_Tyre', 'PoliceLights', 'MetalFaded')
BPR_KEYS = ('ShaderConstantsInstanceData', 'ShaderNamesHash', 'mShaderId', 'part_volume_id', 'NumStates', 'is_shattered_glass',
            'GameExplorerIndex', 'WheelSide', 'lod_distance', 'min_max_lod', 'comparison_function', 'unk1', 'raster_type',
            'texture_sampler_code', 'material_states', 'texture_states', 'deformation', 'Deformation', 'muNum', 'mau', 'maf')

def keys_of(idb): return {k for k in idb.keys() if not k.startswith('_')}
def collect(lib):
    K = collections.defaultdict(set); SH = set(); NODES = set()
    for kind in ('collections', 'objects', 'meshes', 'materials', 'images'):
        for d in getattr(lib, kind):
            K[kind] |= keys_of(d)
    for m in lib.materials:
        if m.get('shader_type'): SH.add(str(m['shader_type']))
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE': NODES.add(n.name); K['texnodes'] |= keys_of(n)
    return K, SH, NODES

# vanilla reference (loaded into a throw-away library read)
with bpy.data.libraries.load(vanilla_path) as (s, d):
    d.collections = list(s.collections); d.materials = list(s.materials)
vanilla_mats = [m for m in d.materials if m]; vanilla_colls = [c for c in d.collections if c]
VK = collections.defaultdict(set); VSH = set(); VN = set()
for c in vanilla_colls:
    VK['collections'] |= keys_of(c)
    for o in c.all_objects:
        VK['objects'] |= keys_of(o)
        if o.data is not None and hasattr(o.data, 'keys'): VK['meshes'] |= keys_of(o.data)
for m in vanilla_mats:
    VK['materials'] |= keys_of(m)
    if m.get('shader_type'): VSH.add(str(m['shader_type']))
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                VN.add(n.name); VK['texnodes'] |= keys_of(n)
                if n.image: VK['images'] |= keys_of(n.image)
vanilla_ids = {d_.name for d_ in vanilla_mats}
for c in vanilla_colls: vanilla_ids |= {o.name for o in c.all_objects}

L = []; problems = 0
def bad(msg):
    global problems; problems += 1; L.append('PROBLEM ' + msg)

# this file (skip datablocks that came from the library load)
cur_mats = [m for m in bpy.data.materials if m.library is None and m.users]
cur_objs = [o for o in bpy.data.objects if o.library is None]
L.append('FILE %s objects=%d materials(used)=%d images=%d' % (bpy.data.filepath, len(cur_objs), len(cur_mats), len([i for i in bpy.data.images if i.library is None and i.users])))
for m in cur_mats:
    st = str(m.get('shader_type', ''))
    if not st: bad('material %s has no shader_type' % m.name)
    elif st not in HPR_SHADERS: bad('material %s shader_type %r is NOT in the HPR exporter table' % (m.name, st))
    if any(w in st for w in BPR_WORDS): bad('material %s uses Burnout shader %s' % (m.name, st))
    if st and st not in VSH: L.append('NOTE material %s shader %s not used by vanilla donor (valid HPR shader)' % (m.name, st))
    if re.search(r'\.\d{3}$', m.name): bad('material name has .00x suffix: %s' % m.name)
    for k in keys_of(m):
        if k not in VK['materials'] or any(b in k for b in BPR_KEYS): bad('material %s key %r not found on vanilla materials' % (m.name, k))
    if m.get('is_shared_asset'): L.append('NOTE shared material %s (must exist in HPR library)' % m.name)
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type != 'TEX_IMAGE': continue
            if n.name not in VN and not re.match(r'^Image Texture', n.name): bad('material %s texture node %r not used on vanilla car' % (m.name, n.name))
            for k in keys_of(n):
                if k not in VK['texnodes'] or any(b in k for b in BPR_KEYS): bad('material %s node %s key %r not on vanilla nodes' % (m.name, n.name, k))
            if n.image:
                im = n.image
                if im.size[0] == 0: bad('material %s node %s image %s has no pixels' % (m.name, n.name, im.name))
                w, h = im.size
                if w and (w & (w - 1) or h & (h - 1)): bad('image %s is %dx%d (not power of two)' % (im.name, w, h))
                for k in keys_of(im):
                    if k not in VK['images'] or any(b in k for b in BPR_KEYS): bad('image %s key %r not on vanilla images' % (im.name, k))
                if im.get('is_shared_asset') and im.name not in {x.image.name for vm in vanilla_mats if vm.node_tree for x in vm.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image}:
                    bad('image %s marked shared but vanilla car never references it' % im.name)
for o in cur_objs:
    for k in keys_of(o):
        if k not in VK['objects'] or any(b in k for b in BPR_KEYS): bad('object %s key %r not on vanilla objects' % (o.name, k))
    if o.type == 'MESH':
        me = o.data
        for k in keys_of(me):
            if k not in VK['meshes']: bad('mesh %s key %r not on vanilla meshes' % (me.name, k))
        if any(len(p.vertices) != 3 for p in me.polygons) and 'PolygonSoup' not in str([c.get('resource_type') for c in o.users_collection]):
            bad('mesh %s has non-triangle faces' % me.name)
        if any(p.material_index >= len(me.materials) or me.materials[p.material_index] is None for p in me.polygons): bad('mesh %s has faces without material' % me.name)
        per = collections.defaultdict(set)
        for p in me.polygons: per[p.material_index].update(p.vertices)
        if per and max(len(v) for v in per.values()) > 65535: bad('mesh %s exceeds 65535 verts per material' % me.name)
        if 'VColor1' not in me.color_attributes and o.users_collection and o.users_collection[0].get('resource_type') != 'PolygonSoupList':
            bad('mesh %s missing VColor1' % me.name)
        for m in me.materials:
            if m and m.library is None and not m.get('shader_type'): bad('mesh %s uses material %s without shader_type' % (me.name, m.name))
    if o.parent is None and o.type == 'MESH': bad('mesh object %s has no parent empty' % o.name)
for c in bpy.data.collections:
    if c.library: continue
    for k in keys_of(c):
        if k not in VK['collections']: bad('collection %s key %r not on vanilla collections' % (c.name, k))
    if not c.get('resource_type') and c.name not in [x.name for x in bpy.context.scene.collection.children if x.name.startswith('VEH_')]:
        L.append('NOTE collection %s has no resource_type' % c.name)
top = [c.name for c in bpy.context.scene.collection.children]
L.append('TOP COLLECTIONS %s' % top)
if any(n.startswith(('PCCMC', 'PUSMC', 'WHE_', '519')) for n in [c.name for c in bpy.data.collections]): bad('Burnout collections still present')
L.append('PROBLEMS %d' % problems)
open(out, 'w', encoding='utf-8').write('\n'.join(L))
print('AUDIT problems', problems)
