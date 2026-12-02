"""Dump an imported HPR blend: collection tree, empties, meshes (materials, VColor stats), materials (shader, textures, custom props)."""
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
L = []
def p(*a): L.append(' '.join(str(x) for x in a))
def tree(c, d=0):
    p('  ' * d + 'COLL', c.name, dict(c.items()) if c.keys() else '')
    for o in sorted(c.objects, key=lambda o: o.name):
        if o.parent and o.parent.name in c.objects: continue
        obj(o, d + 1)
    for ch in c.children: tree(ch, d + 1)
def obj(o, d):
    props = {k: (list(v) if hasattr(v, '__len__') and not isinstance(v, str) else v) for k, v in o.items()}
    s = '  ' * d + '%s %s loc=%s rot=%s sc=%s %s' % (o.type, o.name, [round(x, 3) for x in o.location], [round(x, 3) for x in o.rotation_euler], [round(x, 3) for x in o.scale], props)
    if o.type == 'MESH':
        me = o.data
        vs = [Vector(c) for c in o.bound_box]
        s += ' | v%d f%d mats=%s uv=%s col=%s bb=%s..%s' % (len(me.vertices), len(me.polygons), [m.name if m else None for m in me.materials],
             [u.name for u in me.uv_layers], [(a.name, a.domain, a.data_type) for a in me.color_attributes],
             [round(min(v[i] for v in vs), 3) for i in range(3)], [round(max(v[i] for v in vs), 3) for i in range(3)])
        if me.color_attributes:
            ca = me.color_attributes[0]; n = len(ca.data)
            if n:
                mean = [sum(ca.data[i].color[k] for i in range(n)) / n for k in range(4)]
                mn = [min(ca.data[i].color[k] for i in range(n)) for k in range(4)]
                s += ' VCmean=%s VCmin=%s' % ([round(x, 3) for x in mean], [round(x, 3) for x in mn])
    p(s)
    for ch in sorted(o.children, key=lambda x: x.name): obj(ch, d + 1)
for c in bpy.context.scene.collection.children: tree(c)
p('==== MATERIALS')
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    props = {k: (list(v) if hasattr(v, '__len__') and not isinstance(v, str) else v) for k, v in m.items()}
    tex = []
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                tex.append('%s=%s%s' % (n.name, n.image.name if n.image else None, tuple(n.image.size) if n.image else ''))
    p('MAT', m.name, 'users', m.users, props, tex)
open(out, 'w').write('\n'.join(L))
print('DUMPED', out)
