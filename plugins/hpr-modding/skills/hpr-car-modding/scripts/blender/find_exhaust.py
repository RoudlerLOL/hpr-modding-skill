"""Exhaust tips on the STOCK car's exhaust material values (in place).
Usage: blender -b <build.blend> --python find_exhaust.py -- --reference <ref_slot.blend> [--radius 0.1] [--assign] [--save]
Tips = the build's exhaust effect positions (effects at the rear, low, near the centre - the boost/backfire/smoke copies), else the
model's own tube-shaped islands at the lower rear. Every mesh island touching a tip (within --radius) is an exhaust part.
Material = the material the VANILLA car uses at ITS exhaust tips (values + node names), with only game-generic library maps kept,
and the car's own colour texture (never a library texture, never a black lightmap) or a solid metal grey if it has none.
Without --assign it only reports (EXH lines). Back up first."""
import bpy, bmesh, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
RAD = float(flags['--radius']) if isinstance(flags.get('--radius'), str) else 0.1
R = H.load_reference(flags['--reference']) if isinstance(flags.get('--reference'), str) else None
if R is None: raise SystemExit('ERR pass --reference <ref_slot.blend>')

def extent(meshes):
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    return min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)

def exhaust_points(effect_objs, meshes):
    y0, y1, z0, z1 = extent(meshes); L = y1 - y0; out = []
    for c in effect_objs:
        p = c.matrix_world.translation
        if p.z > z0 - 1 and p.y > y1 - 0.2 * L and abs(p.x) < 0.7 and (p.z - z0) < 0.35 * (z1 - z0): out.append(p.copy())
    return out

# --- the stock exhaust material
rmeshes = [o for o in R.objects if o.type == 'MESH' and o.get('renderable_index', 0) == 0 and o.parent is not None and not o.parent.get('placement')]
reff = [o for o in R.objects if o.type == 'EMPTY' and o.parent is not None and o.parent.get('EffectId') is not None]
rpts = exhaust_points(reff, rmeshes)
votes = {}
for o in rmeshes:
    for p in o.data.polygons:
        q = o.matrix_world @ p.center
        if any((q - t).length < RAD for t in rpts):
            m = o.material_slots[p.material_index].material
            if m and m.get('shader_type') and 'Glass' not in m['shader_type']: votes[m] = votes.get(m, 0) + 1
if not votes: raise SystemExit('ERR could not find the stock exhaust material near the stock exhaust effects')
smat = max(votes, key=votes.get)
print('EXH stock exhaust material %s (%s), %d faces at the stock tips' % (smat.name, smat.get('shader_type'), votes[smat]))

# --- the build's exhaust parts
bmeshes = H.collection_meshes(H.sub('_Graphics'))
beff = [o for o in (H.sub('_Effects').objects if H.sub('_Effects') else []) if o.parent is not None]
tips = exhaust_points(beff, bmeshes)
print('EXH %d exhaust effect positions on the build' % len(tips))
parts = []
for o in bmeshes:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); mw = o.matrix_world
    near = [f for f in bm.faces if any(((mw @ f.calc_center_median()) - t).length < RAD for t in tips)]
    for isl in H.islands(bm, near):
        if len(isl) >= 4: parts.append((o, [f.index for f in isl]))
    bm.free()
print('EXH %d exhaust islands, %d faces' % (len(parts), sum(len(f) for o, f in parts)))
if not parts: raise SystemExit('ERR no exhaust geometry at the exhaust effect positions (check the effects with effects_tool.py list)')

if '--assign' in flags:
    new = smat.copy(); new.name = H.new_hex_id(); new.use_fake_user = False
    allowed = set(H.GENERIC_LIB)
    for n in new.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and n.image.name.split('.')[0] not in allowed: n.image = None
    src = None
    for o, fl in parts:
        m = o.material_slots[o.data.polygons[fl[0]].material_index].material
        src = src or H.base_image(m)
    d = new.node_tree.nodes.get('DiffuseTextureSampler')
    if d is not None:
        d.image = src if src is not None and not H.is_black_texture(src) else H.solid_image((0.32, 0.32, 0.33, 1), H.texture_dir(flags))
    for slot in H.AO_SLOTS:
        ao = new.node_tree.nodes.get(slot)
        if ao is not None and (ao.image is None or H.is_black_texture(ao.image)): ao.image = H.lib_image(H.WHITE_AO)
    for n in new.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and n.image.get('is_shared_asset'): n.image = H.lib_image(n.image.name.split('.')[0])
    new['hpr_preset'] = 'exhaust_stock'; new['hpr_preset_source'] = 'stock exhaust %s' % smat.name
    for o, fl in parts:
        if new.name not in [s.name for s in o.material_slots]: o.data.materials.append(new)
        mi = [s.name for s in o.material_slots].index(new.name)
        for i in fl: o.data.polygons[i].material_index = mi
    print('FIX exhaust: %d faces -> %s (stock exhaust values, colour %s)' % (sum(len(f) for o, f in parts), new.name, d.image.name if d is not None and d.image else '-'))
    H.save(flags)
