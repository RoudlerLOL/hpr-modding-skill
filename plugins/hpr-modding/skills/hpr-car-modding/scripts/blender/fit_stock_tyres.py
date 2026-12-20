"""Put the slot's STOCK tyres on the car's own rims: copied in if missing, sized and centred on each rim (in place).
Usage: blender -b <build.blend> --python fit_stock_tyres.py -- --reference <ref_slot.blend> [--outer-mm FRONT,REAR] [--bead-mm 10] [--lip-mm 8] [--save]
Default for every car unless the user asked for the model's own tyres.
Per corner: the tyre empty (children on Vehicle_Tyre) gets the reference's tyre meshes (all LODs) if it has none. Then the tyre
mesh is scaled and moved inside its empty so that: its axis = the rim's axis, its bead (inner radius) sits --bead-mm under the
rim's outer radius, and its outer sidewall sits --lip-mm inside the rim's outer face. The OUTER size stays the stock tyre's by
default (the car stands on the game's physics wheels: a bigger tyre would sink into the road). --outer-mm F,R sets other
diameters and then raises/lowers that corner by the difference so the tyre still touches the stock ground. Width follows the rim (lip to lip minus 2 x --lip-mm, within 80-150 % of stock).
Rim = the largest spinning non-tyre wheel mesh of that corner. Prints the before/after fit per corner (FIT lines). Back up first."""
import bpy, os, sys, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
BEAD = float(flags.get('--bead-mm', 10)) / 1000; LIP = float(flags.get('--lip-mm', 8)) / 1000
OUTER = [float(x) / 2000 for x in flags['--outer-mm'].split(',')] if isinstance(flags.get('--outer-mm'), str) else None
wc = H.sub('_Wheels')
if wc is None: raise SystemExit('ERR no _Wheels collection: import the reference structure first')
empties = [o for o in wc.objects if o.type == 'EMPTY' and 'placement' in o]
is_tyre = lambda o: any(s.material and s.material.get('shader_type') == 'Vehicle_Tyre' for s in o.material_slots)

def ref_tyres():
    ref = flags.get('--reference')
    if not ref: return {}
    out = {}
    for o in H.load_reference(ref).objects:
        if o.type == 'MESH' and o.parent and o.parent.get('placement') and is_tyre(o):
            out.setdefault(o.parent.get('object_index'), []).append(o)
    return out

def local_pts(o, empty):
    m = empty.matrix_world.inverted() @ o.matrix_world
    return [m @ v.co for v in o.data.vertices]

def radial(pts, cy, cz):
    return [math.hypot(p.y - cy, p.z - cz) for p in pts]

REF = None
corners = {}
for e in empties: corners.setdefault(e['placement'], []).append(e)
done_data = set(); bad = 0
for pl, es in sorted(corners.items()):
    tyre_e = next((e for e in es if any(is_tyre(c) for c in e.children if c.type == 'MESH')), None)
    if tyre_e is None:   # find the tyre slot from the reference
        if REF is None: REF = ref_tyres()
        tyre_e = next((e for e in es if e.get('object_index') in REF), None)
        if tyre_e is None: print('ERR %s: no tyre empty and no --reference tyres for it' % pl); bad += 1; continue
    tyres = [c for c in tyre_e.children if c.type == 'MESH' and is_tyre(c)]
    if not tyres:
        for r in REF[tyre_e['object_index']]:
            o = r.copy(); o.data = r.data.copy(); wc.objects.link(o)
            ml = r.matrix_local.copy(); o.parent = tyre_e; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = ml
            tyres.append(o)
        bpy.context.view_layer.update()   # the copies still have the stock car's world position until now
        print('FIX %s: copied %d stock tyre meshes (LODs) into %s' % (pl, len(tyres), tyre_e.name))
    rims = [c for e in es if e is not tyre_e and e.get('spinnable', True) for c in e.children if c.type == 'MESH' and not is_tyre(c)]
    if not rims: print('ERR %s: no rim mesh found' % pl); bad += 1; continue
    rim_pts_all = {r: local_pts(r, tyre_e) for r in rims}
    def ext(pts): return [min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)]
    rim = max(rims, key=lambda r: (lambda e4: max(e4[1] - e4[0], e4[3] - e4[2]))(ext(rim_pts_all[r])))
    rp = rim_pts_all[rim]
    rcy = (min(p.y for p in rp) + max(p.y for p in rp)) / 2; rcz = (min(p.z for p in rp) + max(p.z for p in rp)) / 2
    r_rim = max(radial(rp, rcy, rcz)); rx0, rx1 = min(p.x for p in rp), max(p.x for p in rp)
    outer_sign = 1 if abs((tyre_e.matrix_world @ Vector((rx1, 0, 0))).x) > abs((tyre_e.matrix_world @ Vector((rx0, 0, 0))).x) else -1
    rim_face = rx1 if outer_sign > 0 else rx0
    lod0 = min(tyres, key=lambda t: t.get('renderable_index', 0))
    tp = local_pts(lod0, tyre_e)
    tcy = (min(p.y for p in tp) + max(p.y for p in tp)) / 2; tcz = (min(p.z for p in tp) + max(p.z for p in tp)) / 2
    tr = radial(tp, tcy, tcz); t_in, t_out = min(tr), max(tr)
    tx0, tx1 = min(p.x for p in tp), max(p.x for p in tp); tw = tx1 - tx0
    r_in_new = r_rim - BEAD
    # the car stands on the game's physics wheels: keep the STOCK outer radius by default so the tyre touches the stock ground
    stock_out = t_out
    if flags.get('--reference'):   # the REAL stock outer radius, from the reference car's own tyre (not a tyre resized earlier)
        if REF is None: REF = ref_tyres()
        rl = [r for r in REF.get(tyre_e.get('object_index'), []) if r.get('renderable_index', 0) == 0]
        if rl:
            rp = [rl[0].matrix_local @ v.co for v in rl[0].data.vertices]
            rcy0 = (min(p.y for p in rp) + max(p.y for p in rp)) / 2; rcz0 = (min(p.z for p in rp) + max(p.z for p in rp)) / 2
            stock_out = max(math.hypot(p.y - rcy0, p.z - rcz0) for p in rp)
    r_out_new = (OUTER[0 if pl.startswith('front') else -1]) if OUTER else stock_out
    if r_out_new - r_in_new < 0.03: print('WARN %s: only %.0f mm of sidewall left: the rim is very big for the stock tyre (use --outer-mm)' % (pl, (r_out_new - r_in_new) * 1000))
    k_side = (r_out_new - r_in_new) / max(1e-6, t_out - t_in)
    s_r = r_in_new / t_in
    tw_new = min(1.5 * tw, max(0.8 * tw, (rx1 - rx0) - 2 * LIP))
    tx_mid_new = rim_face - outer_sign * (LIP + tw_new / 2)
    print('FIT %-11s before: centre off %.1f mm, bead %.1f mm vs rim %.1f mm, outer dia %.0f mm' % (
        pl, 1000 * math.hypot(tcy - rcy, tcz - rcz), 1000 * t_in, 1000 * r_rim, 2000 * t_out))
    for t in tyres:
        if t.data.name in done_data: continue
        done_data.add(t.data.name)
        to_l = tyre_e.matrix_world.inverted() @ t.matrix_world; back = to_l.inverted()
        tmid = (tx0 + tx1) / 2
        for v in t.data.vertices:
            p = to_l @ v.co
            dy, dz = p.y - tcy, p.z - tcz; r = math.hypot(dy, dz)
            rn = r_in_new + (r - t_in) * k_side if r > 1e-6 else r
            f = rn / r if r > 1e-6 else 1.0
            q = Vector(((p.x - tmid) * tw_new / tw + tx_mid_new, rcy + dy * f, rcz + dz * f))
            v.co = back @ q
        if 'object_radius' in t: t['object_radius'] = float(t['object_radius']) * r_out_new / t_out
        t.data.update()
    print('FIT %-11s after : centred on rim, bead %.1f mm (= rim %.1f - %.0f), outer sidewall %.0f mm inside the rim face, outer dia %.0f mm' % (
        pl, 1000 * r_in_new, 1000 * r_rim, BEAD * 1000, LIP * 1000, 2000 * r_out_new))
    print('FIT %-11s width %.0f -> %.0f mm, sidewall %.0f -> %.0f mm' % (pl, tw * 1000, tw_new * 1000, (t_out - t_in) * 1000, (r_out_new - r_in_new) * 1000))
    lift = r_out_new - stock_out
    if abs(lift) > 0.0005:   # a bigger/smaller tyre: raise/lower the whole corner so the tyre still sits on the stock ground
        for e in es: e.location.z += lift
        print('FIT %-11s wheel moved %+.0f mm so the bigger/smaller tyre still touches the stock ground' % (pl, lift * 1000))
print('FIT done, %d problem(s)' % bad)
if not bad: H.save(flags)
