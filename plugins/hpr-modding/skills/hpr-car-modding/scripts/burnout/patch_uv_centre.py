"""blender -b <ID'd car.blend> --python patch_uv_centre.py
Re-place every face's UVs by whole tiles using the face CENTRE (not its lowest corner), on all UV layers,
for all body/interior/wheel meshes. Names, IDs, materials and everything else are untouched. Saves the file."""
import bpy, math
fixed = 0; meshes = 0; seen = set()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data.name in seen or not o.users_collection: continue
    if o.users_collection[0].get('resource_type') not in ('GraphicsSpec', 'WheelGraphicsSpec'): continue
    seen.add(o.data.name); me = o.data; meshes += 1
    base = me.uv_layers.get('UVMap') or me.uv_layers[0]
    for p in me.polygons:
        li = list(p.loop_indices)
        mu = sum(base.data[i].uv[0] for i in li) / len(li); mv = sum(base.data[i].uv[1] for i in li) / len(li)
        du = -math.floor(mu); dv = -math.floor(mv)
        if du or dv:
            fixed += 1
            for lay in me.uv_layers:
                for i in li:
                    u, v = lay.data[i].uv; lay.data[i].uv = (u + du, v + dv)
    lo = min(base.data[i].uv[0] for i in range(len(me.loops))); hi = max(base.data[i].uv[0] for i in range(len(me.loops)))
    vlo = min(base.data[i].uv[1] for i in range(len(me.loops))); vhi = max(base.data[i].uv[1] for i in range(len(me.loops)))
    print('PATCH mesh %-14s u %.3f..%.3f v %.3f..%.3f' % (o.name, lo, hi, vlo, vhi))
bpy.ops.wm.save_mainfile()
print('PATCH faces moved', fixed, 'meshes', meshes, 'saved', bpy.data.filepath)
