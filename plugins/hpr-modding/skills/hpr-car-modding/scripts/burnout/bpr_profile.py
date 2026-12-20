import bpy, sys, collections
from mathutils import Vector, Matrix
out = sys.argv[sys.argv.index('--') + 1]
ROT = Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
g = next(c for c in bpy.data.collections if c.get('resource_type') == 'GraphicsSpec' and c.name.endswith('_Graphics'))
def lod0(e):
    k = [c for c in e.children if c.type == 'MESH']
    return min(k, key=lambda c: (c.get('renderable_index', 99), c.get('lod_distance', 1e9))) if k else None
acc = collections.defaultdict(lambda: {'n': 0, 'pts': [], 'uv2': 0, 'objs': set(), 'nrm': Vector()})
for e in g.objects:
    if e.type != 'EMPTY' or e.get('is_shattered_glass'): continue
    m = lod0(e)
    if not m: continue
    me = m.data; W = ROT @ m.matrix_world
    u2 = me.uv_layers[1].data if len(me.uv_layers) > 1 else None
    for p in me.polygons:
        mat = me.materials[p.material_index]
        a = acc[mat.name if mat else None]; a['n'] += 1; a['pts'].append(W @ p.center); a['objs'].add(e.name)
        a['nrm'] += (W.to_3x3() @ p.normal)
        if u2 and any(abs(u2[i].uv[0]) + abs(u2[i].uv[1]) > 1e-4 for i in p.loop_indices): a['uv2'] += 1
L = []
for mn, a in sorted(acc.items(), key=lambda kv: -kv[1]['n']):
    m = bpy.data.materials.get(mn) if mn else None
    pts = a['pts']; c = sum(pts, Vector()) / len(pts)
    lo = Vector(map(min, *[tuple(p) for p in pts])); hi = Vector(map(max, *[tuple(p) for p in pts]))
    tx = []
    if m and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                im = n.image; al = list(im.pixels)[3::4] if im.size[0] else [1]
                tx.append('%s=%s%s a%.2f' % (n.name.replace('TextureSampler', ''), im.name, tuple(im.size), sum(al) / len(al)))
    L.append('MAT %s %-48s faces=%5d uv2faces=%5d parts=%d centre=%s box=%s..%s\n    tex=%s' % (mn, m.get('shader_type') if m else None, a['n'], a['uv2'], len(a['objs']),
             tuple(round(x, 2) for x in c), tuple(round(x, 2) for x in lo), tuple(round(x, 2) for x in hi), tx))
open(out, 'w').write('\n'.join(L)); print('PROFILE', len(L))
