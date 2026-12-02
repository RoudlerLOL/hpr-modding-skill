# probe_mirror_mats.py: read-only. Rear light zone (y > 2.1, z 0.5-0.85, |x| < 0.9), all mesh objects: every face is matched to the
# nearest face centre of its mirror (x -> -x). Reports faces whose mirror twin has a DIFFERENT material or no twin within 3 mm,
# grouped by (side, own material, twin material) with bbox. -- <out>
import bpy, sys, collections
from mathutils import Vector, kdtree
out = sys.argv[sys.argv.index('--') + 1]; L = []
faces = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.materials or o.hide_render: continue
    mw = o.matrix_world
    for p in o.data.polygons:
        c = mw @ p.center
        if c.y > 2.1 and 0.5 < c.z < 0.85 and abs(c.x) < 0.9:
            faces.append((c, o.data.materials[p.material_index].name if o.data.materials[p.material_index] else '-', o.name, p.hide))
kd = kdtree.KDTree(len(faces))
for i, f in enumerate(faces): kd.insert(f[0], i)
kd.balance()
st = collections.defaultdict(lambda: [0, [9] * 3, [-9] * 3])
for c, mn, on, hid in faces:
    if abs(c.x) < 0.002: continue
    m = Vector((-c.x, c.y, c.z)); co, j, d = kd.find(m)
    tw = faces[j][1] if d < 0.003 else 'NO TWIN'
    if tw != mn:
        k = ('-X' if c.x < 0 else '+X', mn, tw); s = st[k]; s[0] += 1
        for a in range(3): s[1][a] = min(s[1][a], c[a]); s[2][a] = max(s[2][a], c[a])
names = {}
for m in bpy.data.materials: names[m.name] = m.get('shader_type')
for k, s in sorted(st.items(), key=lambda kv: -kv[1][0]):
    L.append('%s %s (%s) vs twin %s (%s): %d faces, x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f' % (k[0], k[1], names.get(k[1]), k[2], names.get(k[2]), s[0], s[1][0], s[2][0], s[1][1], s[2][1], s[1][2], s[2][2]))
L.append('total faces in zone %d' % len(faces))
open(out, 'w').write('\n'.join(L)); print('PROBE mirror', len(L))
