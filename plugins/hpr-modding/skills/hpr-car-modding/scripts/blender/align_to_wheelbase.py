"""Put the car on the stock car's wheelbase (in place, on a COPY of the source, before building).
Usage: blender -b <Car>_aligned.blend --python align_to_wheelbase.py -- --reference <ref_slot.blend> [--align rear|front] [--out work\\wheels_pos.json] [--save]
Cars drive badly when their axles are far from the slot's stock axles (the wheel empties feed the game's physics).
The model keeps its own wheelbase and track (it is NOT stretched), but it is moved so that one axle sits EXACTLY on the
stock axle: --align rear (default) or front. Its height is set so that axle's wheel centre = the stock wheel centre height.
Prints the stock and new axles, how far the other axle lands from stock, and writes the wheel-centre positions the build
must give the wheel empties (--out JSON: placement -> [x, y, z]). Assumes metres, front at -Y. Back up first."""
import bpy, bmesh, os, sys, json
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
ALIGN = flags.get('--align', 'rear') if isinstance(flags.get('--align'), str) else 'rear'
R = H.load_reference(flags['--reference']) if isinstance(flags.get('--reference'), str) else None
if R is None: raise SystemExit('ERR pass --reference <ref_slot.blend>')

# stock wheel centres: the stock wheel empties (world)
stock = {}
for o in R.objects:
    if o.type == 'EMPTY' and o.get('placement'):
        stock.setdefault(o['placement'], o.matrix_world.translation.copy())
if len(stock) < 4: raise SystemExit('ERR the reference has no 4 wheel empties')
sax = {ax: (stock[ax + 'right'] + stock[ax + 'left']) / 2 for ax in ('front', 'rear')}

# source wheel centres: per corner the largest Y/Z-square outboard island (the tyre)
corners = {}
roots = [o for o in bpy.context.scene.objects if o.parent is None]
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table()
    for isl in H.islands(bm, list(bm.faces)):
        co = [v.co for f in isl for v in f.verts]
        mn = Vector([min(c[i] for c in co) for i in range(3)]); mx = Vector([max(c[i] for c in co) for i in range(3)])
        d = mx - mn; c = (mn + mx) / 2
        if 0.45 < d.y < 1.05 and 0.9 < d.y / max(d.z, 1e-6) < 1.1 and abs(c.x) > 0.4 and c.z < 0.8:
            key = ('front' if c.y < 0 else 'rear') + ('right' if c.x < 0 else 'left')
            corners.setdefault(key, []).append((c, d.y, mn.x, mx.x))
    bm.free()
missing = [k for k in stock if k not in corners]
if missing: raise SystemExit('ERR could not find the model wheels %s: check scale (metres) and orientation (front -Y)' % missing)
src = {}
for k, isl in corners.items():   # the tyre is often several islands (sidewalls, tread): centre = middle of all of them across x
    big = max(i[1] for i in isl); parts = [i for i in isl if i[1] > 0.9 * big]
    c = max(parts, key=lambda i: i[1])[0].copy(); c.x = (min(i[2] for i in parts) + max(i[3] for i in parts)) / 2
    src[k] = c
max_ = {ax: (src[ax + 'right'] + src[ax + 'left']) / 2 for ax in ('front', 'rear')}

off = Vector((-max_[ALIGN].x, sax[ALIGN].y - max_[ALIGN].y, sax[ALIGN].z - max_[ALIGN].z))
for o in roots: o.location += off
new = {k: v + off for k, v in src.items()}
other = 'front' if ALIGN == 'rear' else 'rear'
wb_s = sax['rear'].y - sax['front'].y; wb_m = max_['rear'].y - max_['front'].y
print('WB stock wheelbase %.3f m, model %.3f m (%+.0f mm)' % (wb_s, wb_m, (wb_m - wb_s) * 1000))
print('WB moved the model by (%.3f, %.3f, %.3f): %s axle ON the stock %s axle' % (*off, ALIGN, ALIGN))
o_new = (new[other + 'right'] + new[other + 'left']) / 2
print('WB %s axle lands %+.0f mm (fore/aft) and %+.0f mm (height) from the stock %s axle' % (other, (o_new.y - sax[other].y) * 1000, (o_new.z - sax[other].z) * 1000, other))
for k in sorted(new): print('WB wheel %-10s stock (%.3f, %.3f, %.3f) -> model (%.3f, %.3f, %.3f)' % (k, *stock[k], *new[k]))
out = flags.get('--out') if isinstance(flags.get('--out'), str) else os.path.join(os.path.dirname(bpy.data.filepath), 'work', 'wheels_pos.json')
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump({'align': ALIGN, 'offset': list(off), 'wheel_centres': {k: list(v) for k, v in new.items()}}, open(out, 'w'), indent=1)
print('WB wrote', out, '(give the wheel empties these positions in the build)')
H.save(flags)
