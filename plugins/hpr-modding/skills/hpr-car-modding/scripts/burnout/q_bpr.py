"""blender -b bpr.blend --python q_bpr.py -- out.json : Burnout rim diffuse, window diffuse, PoliceLights min z (HPR-up = Burnout z)"""
import bpy, sys, json
out = sys.argv[sys.argv.index('--') + 1]; R = dict(rim=None, win=None, police_z=None)
wc = next(c for c in bpy.data.collections if c.get('resource_type') == 'WheelGraphicsSpec' and c.name.endswith('_Graphics'))
for o in sorted([o for o in wc.objects if o.type == 'MESH'], key=lambda o: o.get('renderable_index', 99)):
    for m in o.data.materials:
        if m and 'WheelChrome' in str(m.get('shader_type', '')):
            n = m.node_tree.nodes.get('DiffuseTextureSampler')
            if n and n.image and not R['rim']: R['rim'] = n.image.name
gc = next(c for c in bpy.data.collections if c.get('resource_type') == 'GraphicsSpec' and c.name.endswith('_Graphics'))
best = 0; zs = []
for o in [o for o in gc.objects if o.type == 'MESH' and o.get('renderable_index', 0) == 0]:
    W = o.matrix_world
    for mi, m in enumerate(o.data.materials):
        if not m: continue
        st = str(m.get('shader_type', '')); fs = [p for p in o.data.polygons if p.material_index == mi]
        if 'Window' in st and len(fs) > best:
            n = m.node_tree.nodes.get('DiffuseTextureSampler')
            if n and n.image: R['win'] = n.image.name; best = len(fs)
        if 'PoliceLights' in st: zs += [(W @ o.data.vertices[v].co).z for p in fs for v in p.vertices]
R['police_z'] = min(zs) if zs else None
R['police_zmax'] = max(zs) if zs else None   # roof bar top; grille strobes must not set the lightbar zone (Inferno Van, Spur)
json.dump(R, open(out, 'w'))
