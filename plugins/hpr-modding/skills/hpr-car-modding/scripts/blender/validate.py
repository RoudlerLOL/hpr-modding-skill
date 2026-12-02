"""Pre-ID / pre-export checks of an HPR build blend (what the exporter rejects + handoff lessons)."""
import bpy, os, re, collections
P = []
def bad(*a): P.append('PROBLEM ' + ' '.join(str(x) for x in a))
veh = next(c for c in bpy.data.collections if c.name.startswith('VEH_') and c.name.endswith('_MS'))
objs = [o for c in [veh] + list(veh.children_recursive) for o in c.objects]
meshes = [o for o in objs if o.type == 'MESH' and o.users_collection[0].name.endswith(('_Graphics', '_Wheels'))]
for o in meshes:
    me = o.data
    if any(len(p.vertices) != 3 for p in me.polygons): bad(o.name, 'not triangulated')
    if not me.materials or any(m is None for m in me.materials): bad(o.name, 'face without material')
    for nm in ('UVMap', 'UV2Map', 'UV3Map'):
        if nm not in me.uv_layers: bad(o.name, 'missing', nm)
    vc = me.color_attributes.get('VColor1')
    if vc is None or vc.domain != 'CORNER' or vc.data_type != 'BYTE_COLOR': bad(o.name, 'VColor1 missing/wrong')
    elif any(tuple(round(x, 3) for x in d.color) != (1, 1, 1, 1) for d in vc.data): bad(o.name, 'VColor1 not white')
    if len(me.color_attributes) != 1: bad(o.name, 'extra colour attributes', [a.name for a in me.color_attributes])
    per = collections.defaultdict(set)
    for p in me.polygons: per[p.material_index].update(p.vertices)
    for i, v in per.items():
        if len(v) > 65535: bad(o.name, 'material', me.materials[i].name, 'has', len(v), 'verts')
    for k in ('renderable_index', 'object_center', 'object_radius', 'flags0', 'flags1', 'is_shared_asset'):
        if k not in o: bad(o.name, 'missing prop', k)
empties = [o for o in objs if o.type == 'EMPTY' and 'object_index' in o]
for cname in ('_Graphics', '_Wheels'):
    idx = sorted(o['object_index'] for o in empties if o.users_collection[0].name.endswith(cname))
    if idx != list(range(len(idx))): bad(cname, 'object indices not contiguous', idx)
for o in empties:
    if o.users_collection[0].name.endswith('_Wheels') and o.get('placement') not in ('frontleft', 'frontright', 'rearleft', 'rearright'): bad(o.name, 'placement')
    if not o.children: bad(o.name, 'empty has no mesh')
used_mats = {m for o in meshes for m in o.data.materials if m}
used_imgs = set()
for m in used_mats:
    if re.search(r'\.\d{3}$', m.name): bad('material name', m.name)
    if not m.get('shader_type'): bad('material', m.name, 'no shader_type')
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image: used_imgs.add(n.image)
for im in used_imgs:
    w, h = im.size
    if re.search(r'\.\d{3}$', im.name): bad('image name', im.name)
    if w < 4 or h < 4 or (w & (w - 1)) or (h & (h - 1)): bad('image size', im.name, w, h)
    if not im.packed_file and not os.path.exists(bpy.path.abspath(im.filepath)): bad('image file missing', im.name, im.filepath)
print('VALIDATE meshes %d, materials %d, images %d (%d game-library)' % (len(meshes), len(used_mats), len(used_imgs), sum(1 for i in used_imgs if i.get('is_shared_asset'))))
for e in sorted(empties, key=lambda e: (e.users_collection[0].name, e['object_index'])):
    print('VALIDATE', e.users_collection[0].name, e['object_index'], e.get('placement', ''), [round(x, 4) for x in e.location], [c.name for c in e.children])
for p in P: print(p)
print('VALIDATE problems:', len(P))
