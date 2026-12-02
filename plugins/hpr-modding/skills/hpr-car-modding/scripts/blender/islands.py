"""Dump mesh islands (linked faces) per object to JSON. Usage: -- <out.json>"""
import bpy, bmesh, sys, json
out = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    seen = set(); mw = o.matrix_world
    for f0 in bm.faces:
        if f0.index in seen: continue
        stack = [f0]; seen.add(f0.index); faces = []
        while stack:
            f = stack.pop(); faces.append(f.index)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); stack.append(g)
        vs = {v.index: mw @ v.co for i in faces for v in bm.faces[i].verts}
        xs = [v.x for v in vs.values()]; ys = [v.y for v in vs.values()]; zs = [v.z for v in vs.values()]
        out.append({'obj': o.name, 'n': len(faces), 'faces': faces,
                    'min': [round(min(xs), 2), round(min(ys), 2), round(min(zs), 2)],
                    'max': [round(max(xs), 2), round(max(ys), 2), round(max(zs), 2)]})
    bm.free()
json.dump(out, open(sys.argv[sys.argv.index('--') + 1], 'w'))
print('ISL', len(out))
