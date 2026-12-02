"""Get under the stock car's material count without changing the look (in place).
Usage: blender -b <build.blend> --python tidy_materials.py -- [--save]
1. Drops material slots no face uses (e.g. what was left after classify_glass.py --assign / make_plate.py).
2. Merges materials that are identical: same HPR shader, same preset, same textures in every slot, same values.
Prints TIDY lines and the material count. If still over the stock count, atlas small materials (several small textures
into one, UVs remapped) - see build.md. Back up first."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
meshes = H.collection_meshes(H.veh_collection())
def count(): return len({s.material for o in meshes for s in o.material_slots if s.material})
before = count()
dropped = 0
for o in meshes:
    used = {p.material_index for p in o.data.polygons}
    for i in sorted(range(len(o.material_slots)), reverse=True):
        if i not in used:
            o.active_material_index = i; bpy.context.view_layer.objects.active = o
            with bpy.context.temp_override(object=o): bpy.ops.object.material_slot_remove()
            dropped += 1
def key(m):
    tex = tuple(sorted((n.name, n.image.name if n.image else None) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE')) if m.node_tree else ()
    vals = tuple(sorted((k, str(m[k])) for k in m.keys() if not k.startswith('_') and k not in ('hpr_preset_source',)))
    return (m.get('shader_type'), tex, vals)
groups = {}
for m in {s.material for o in meshes for s in o.material_slots if s.material}:
    groups.setdefault(key(m), []).append(m)
merged = 0
for ms in groups.values():
    if len(ms) < 2: continue
    keep = sorted(ms, key=lambda m: m.name)[0]
    for m in ms:
        if m is not keep: m.user_remap(keep); merged += 1
for o in meshes:   # a merge can leave the same material in two slots of one mesh: fold them
    names = [s.material.name if s.material else None for s in o.material_slots]
    first = {}
    for i, n in enumerate(names): first.setdefault(n, i)
    remap = {i: first[n] for i, n in enumerate(names)}
    if any(i != j for i, j in remap.items()):
        for p in o.data.polygons: p.material_index = remap[p.material_index]
print('TIDY dropped %d unused slots, merged %d identical materials: %d -> %d materials' % (dropped, merged, before, count()))
H.save(flags)
