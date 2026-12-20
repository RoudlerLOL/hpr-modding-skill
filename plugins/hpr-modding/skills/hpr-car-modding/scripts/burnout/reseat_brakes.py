"""blender -b <car.blend> --python reseat_brakes.py   (run after patch_wheels.py)
Puts the vanilla disc + caliper just behind the rim's cut-out spoke disc (the 1Bit alpha faces). build_car's spoke test
can be fooled by deep rims (LM Classic: brakes ended 0.25 m inboard). Left wheels share the right meshes. Saves."""
import bpy
from mathutils import Vector
GAP = 0.015
def role(e):
    sh = [m.get('shader_type', '') for c in e.children if c.type == 'MESH' for m in c.data.materials if m]
    if not e.get('spinnable', True): return 'Caliper'
    if 'Vehicle_Tyre' in sh: return 'Tyre'
    if any('Brakedisc' in s for s in sh): return 'Disc'
    if any(s == 'Vehicle_Wheel_Opaque' for s in sh): return 'Rim'
    return None
groups = {}
for e in bpy.data.objects:
    if e.type == 'EMPTY' and str(e.get('placement', '')).endswith('right'):
        r = role(e)
        if r: groups.setdefault(e['placement'], {})[r] = e
for pl, g in groups.items():
    if 'Rim' not in g: continue
    rim = next(c for c in g['Rim'].children if c.type == 'MESH'); W = rim.matrix_world; me = rim.data
    ai = [i for i, m in enumerate(me.materials) if m and m.get('shader_type') == 'Vehicle_Wheel_1Bit_Alpha']
    cx = W.translation.x; s = 1.0 if cx >= 0 else -1.0
    # spoke disc = the flat (axle-facing) alpha faces with the most area, by outward position (inner lip faces don't count)
    import collections
    h = collections.Counter()
    for p in me.polygons:
        n = (W.to_3x3() @ p.normal).normalized()
        if p.material_index in ai and abs(n.x) > 0.8: h[round(((W @ p.center).x - cx) * s, 2)] += p.area
    if not h: print('BRK %s: no flat alpha rim faces, skipped' % pl); continue
    spoke = max(h.items(), key=lambda x: x[1])[0]
    for r in ('Disc', 'Caliper'):
        if r not in g: continue
        for ob in [c for c in g[r].children if c.type == 'MESH']:
            Wo = ob.matrix_world; out = max(((Wo @ v.co).x - cx) * s for v in ob.data.vertices)
            d = out - (spoke - GAP)
            local = Wo.to_3x3().inverted() @ Vector((-s * d, 0.0, 0.0))
            ob.data.transform(__import__('mathutils').Matrix.Translation(local))
            print('BRK %s %s: outermost %.3f -> %.3f (spoke disc at %.3f)' % (pl, r, out, out - d, spoke))
bpy.ops.wm.save_mainfile()
