"""blender -b donor.blend --python q_donor.py -- out.json : per material shader, face count, mean y/x/z, glass + siren params"""
import bpy, sys, json
out = sys.argv[sys.argv.index('--') + 1]; R = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.users_collection: continue
    rt = o.users_collection[0].get('resource_type', '')
    W = o.matrix_world
    for mi, m in enumerate(o.data.materials):
        if not m: continue
        fs = [p for p in o.data.polygons if p.material_index == mi]
        if not fs: continue
        d = R.setdefault(m.name, dict(shader=str(m.get('shader_type', '')), faces=0, sx=0.0, sy=0.0, sz=0.0, rt=rt,
                                      glass=list(m.get('mGlassControls', [])), em=list(m.get('gEmissiveColour', []))[:3]))
        for p in fs:
            c = W @ p.center; d['faces'] += 1; d['sx'] += c.x; d['sy'] += c.y; d['sz'] += c.z
for d in R.values():
    n = d['faces']; d['x'], d['y'], d['z'] = d.pop('sx') / n, d.pop('sy') / n, d.pop('sz') / n
json.dump(R, open(out, 'w'), indent=0)
