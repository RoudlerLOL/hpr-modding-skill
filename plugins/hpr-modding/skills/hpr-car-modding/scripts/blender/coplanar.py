"""Coplanar duplicate faces in the body mesh: faces whose centres coincide (<0.6 mm) with near-parallel normals, different or same material."""
import bpy, collections
from mathutils import Vector, kdtree
ob = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('AGR_Body'))
me = ob.data; ps = me.polygons
kd = kdtree.KDTree(len(ps))
for p in ps: kd.insert(p.center, p.index)
kd.balance()
pairs = collections.Counter(); seen = set()
for p in ps:
    for co, j, d in kd.find_range(p.center, 0.0006):
        if j <= p.index or (p.index, j) in seen: continue
        q = ps[j]
        if abs(p.normal.dot(q.normal)) > 0.98 and abs(p.area - q.area) < 0.3 * max(p.area, q.area):
            seen.add((p.index, j))
            pairs[(me.materials[p.material_index].name, me.materials[q.material_index].name, 'same-dir' if p.normal.dot(q.normal) > 0 else 'opposite')] += 1
for k, n in pairs.most_common(): print('COPLANAR', n, k)
print('COPLANAR_TOTAL', sum(pairs.values()))
