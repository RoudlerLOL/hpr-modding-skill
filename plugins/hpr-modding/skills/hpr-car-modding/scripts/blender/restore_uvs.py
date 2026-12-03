"""Put the source model's own UVs back on build faces (in place). Fixes lamps/badges/trim whose texture "disappeared" because
their UVs were collapsed to one spot (every face showing one flat colour of the atlas).
Usage: blender -b <build.blend> --python restore_uvs.py -- <source or aligned.blend> [--materials a,b,... | --lamps | --all]
                                                         [--offset x,y,z] [--save]
Each selected build face is matched to the source face at the same place (build = source + offset; the offset is found
automatically when the build is the source moved without scaling) and gets that face's UVMap coordinates, loop by loop.
--lamps = every material with a lamp channel or the unlit_lamp/taillight_red/headlight_lens preset. Prints UVR lines. Back up first."""
import bpy, os, sys
import numpy as np
from mathutils import Vector, kdtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
src_path = pos[0]
with bpy.data.libraries.load(src_path, link=False) as (df, dt): dt.objects = list(df.objects)
src = [o for o in dt.objects if o is not None and o.type == 'MESH' and o.data.uv_layers]
build = H.collection_meshes(H.sub('_Graphics'))

def allpts(objs):
    out = []
    for o in objs:
        a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
        m = np.array(o.matrix_world); out.append(a @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(out)

if isinstance(flags.get('--offset'), str):
    off = Vector(map(float, flags['--offset'].split(',')))
else:
    def wheelish(o):
        while o is not None:
            if any(k in o.name.lower() for k in ('wheel', 'calliper', 'caliper', 'tyre', 'tire', 'polysurface')): return True
            o = o.parent
        return False
    s, b = allpts([o for o in src if not wheelish(o)]), allpts(build)
    ss, bs = s.max(0) - s.min(0), b.max(0) - b.min(0)
    off = Vector(((b.min(0) + b.max(0)) / 2 - (s.min(0) + s.max(0)) / 2).tolist())
    print('UVR auto offset (%.4f, %.4f, %.4f), size source %s build %s' % (*off, np.round(ss, 3), np.round(bs, 3)))
    if np.abs(ss - bs).max() > 0.01: print('WARN sizes differ: the build is scaled/stretched - pass --offset and check the matches')

kd = kdtree.KDTree(sum(len(o.data.polygons) for o in src)); faces = []
for o in src:
    mw = o.matrix_world
    for p in o.data.polygons:
        kd.insert(mw @ p.center + off, len(faces)); faces.append((o, p.index))
kd.balance()

def wanted(m):
    if m is None: return False
    if '--all' in flags: return True
    if isinstance(flags.get('--materials'), str): return m.name in flags['--materials'].split(',')
    return bool(m.get('hpr_lamp_channel')) or m.get('hpr_preset') in ('unlit_lamp', 'taillight_red', 'headlight_lens', 'lit_lamp', 'lit_lamp_reverse')

done = miss = 0
for o in build:
    uvl = o.data.uv_layers.get('UVMap')
    if uvl is None: continue
    mw = o.matrix_world
    for p in o.data.polygons:
        m = o.material_slots[p.material_index].material if p.material_index < len(o.material_slots) else None
        if not wanted(m): continue
        co, idx, dist = kd.find(mw @ p.center)
        if dist > 0.002: miss += 1; continue
        so, si = faces[idx]; sp = so.data.polygons[si]; suv = so.data.uv_layers.active
        sverts = [(so.matrix_world @ so.data.vertices[so.data.loops[li].vertex_index].co + off, li) for li in sp.loop_indices]
        for li in p.loop_indices:
            v = mw @ o.data.vertices[o.data.loops[li].vertex_index].co
            best = min(sverts, key=lambda t: (t[0] - v).length)
            uvl.data[li].uv = suv.data[best[1]].uv
        done += 1; m['hpr_uvs_from_source'] = 1   # the audit trusts source UVs even when they sit in a small atlas area
print('UVR restored UVs on %d faces, %d faces had no source twin within 2 mm' % (done, miss))
for o in dt.objects:
    if o is not None and o.users == 0: bpy.data.objects.remove(o)
H.save(flags)
