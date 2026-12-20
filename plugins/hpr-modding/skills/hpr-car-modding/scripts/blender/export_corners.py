"""Detect corner data that both HPR mesh writers collapse into one vertex per material."""
import math

def check_export_corners(objects, fail, ok):
    total = 0
    for obj in objects:
        m = obj.data
        m.calc_normals_split()
        layers = [u for u in m.uv_layers if u.name in ('UVMap','UV2Map','UV3Map','UV6Map')]
        seen = {}
        conflicts = {}
        for f in m.polygons:
            mi = f.material_index
            for j in f.loop_indices:
                loop = m.loops[j]
                key = (mi, loop.vertex_index)
                if key not in seen:
                    seen[key] = j
                    continue
                a = seen[key]
                n0, n1 = m.loops[a].normal, loop.normal
                if n0.angle(n1, 0.0) > math.radians(1):
                    conflicts.setdefault((mi,'normal'), set()).add(key[1])
                for u in layers:
                    if (u.data[a].uv-u.data[j].uv).length_squared > 1e-12:
                        conflicts.setdefault((mi,u.name), set()).add(key[1])
        total += len(seen)
        for (mi, attr), verts in sorted(conflicts.items()):
            mat = m.materials[mi] if mi < len(m.materials) else None
            fail('%s / %s: %d shared vertices lose %s data in the HPR writer. Split the mesh at those seams and preserve corner UVs, normals and weights.' % (obj.name, mat.name if mat else mi, len(verts), attr))
    if total:
        print('CHECK inspected %d material vertices for normal and UV conflicts' % total)
