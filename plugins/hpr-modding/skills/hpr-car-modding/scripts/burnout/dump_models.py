import bpy, sys, collections
out = sys.argv[sys.argv.index('--') + 1]
L = []
for c in sorted(bpy.data.collections, key=lambda c: c.name):
    L.append('COLL %s rt=%s objs=%d' % (c.name, c.get('resource_type'), len(c.objects)))
for e in sorted([o for o in bpy.data.objects if o.type == 'EMPTY'], key=lambda o: o.name):
    kids = [k for k in e.children if k.type == 'MESH']
    L.append('EMPTY %-22s coll=%s keys=%s' % (e.name, [c.name for c in e.users_collection], {k: (list(e[k]) if hasattr(e[k], '__len__') and not isinstance(e[k], str) else e[k]) for k in e.keys() if not k.startswith('_') and k not in ('object_center',)}))
    for k in sorted(kids, key=lambda k: k.get('renderable_index', -1)):
        mats = sorted({m.name for m in k.data.materials if m})
        L.append('   MESH %-26s rend=%s faces=%d shared=%s mats=%s' % (k.name, k.get('renderable_index'), len(k.data.polygons), k.get('is_shared_asset'), mats[:8]))
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    if not m.users: continue
    tx = sorted('%s=%s%s' % (n.name, n.image.name, '(S)' if n.image.get('is_shared_asset') or getattr(n.image, 'is_shared_asset', False) else '') for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image) if m.node_tree else []
    L.append('MAT %-30s shared=%s %s %s' % (m.name, m.get('is_shared_asset'), m.get('shader_type'), tx))
open(out, 'w', encoding='utf-8').write('\n'.join(L)); print('DUMP', len(L))
