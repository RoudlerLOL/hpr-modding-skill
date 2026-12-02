"""Split a source car's wheels into HPR wheel parts: tyre / rim / disc / caliper / decal (read-only on the blend).
Usage: blender -b <source.blend> --python classify_wheels.py -- <out.json> [--axles fy,fz,ry,rz] [--render <outprefix>]
Assumes real size in metres, front at -Y, X = sideways (CSR2 / Sketchfab rips usually are; scale first if not).
Works per connected island (linked faces) over every mesh, in world space, so wheels fused into one mesh are fine.
Output JSON: axles + one entry per island {object, faces, class, why, features}. Prints a short summary (WH lines).
--render: false-colour EEVEE close-ups of the front-right and rear-right wheel (tyre grey, rim blue, disc orange,
caliper red, decal green, unknown magenta) so you can check the split before building.
Classes are heuristics: always check the render. Material-name hints (tyre/tire, rim/wheel, disc/rotor, caliper) win
when they agree with the geometry, and are reported when they don't."""
import bpy, bmesh, sys, json, math, re
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
opt = {argv[i]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith('--')}
dg = bpy.context.evaluated_depsgraph_get()

HINTS = [('tyre', r'tyre|tire|rubber|sidewall|tread'), ('caliper', r'cal+iper|brake_?cal'),
         ('disc', r'disc|disk|rotor|brake(?!_?cal)'), ('decal', r'decal|logo|badge|letter|emblem'),
         ('rim', r'rim|wheel|spoke|hub|nut|lug|barrel')]

def hint(name):
    n = name.lower()
    for cls, rx in HINTS:
        if re.search(rx, n): return cls
    return None

# ---------------------------------------------------------------- islands of every mesh (world space)
isl = []
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.visible_get(): continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table()
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        st = [f0]; seen.add(f0.index); fs = []
        while st:
            f = st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs = list({v for f in fs for v in f.verts})
        co = [v.co.copy() for v in vs]
        mi = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        ma = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        mats = {}
        for f in fs:
            mn = o.material_slots[f.material_index].name if f.material_index < len(o.material_slots) else ''
            mats[mn] = mats.get(mn, 0) + 1
        mn = max(mats, key=mats.get); mat = bpy.data.materials.get(mn)
        isl.append({'object': o.name, 'faces': [f.index for f in fs], 'co': co, 'min': mi, 'max': ma,
                    'area': sum(f.calc_area() for f in fs),
                    'nx': sum(abs(f.normal.x) * f.calc_area() for f in fs),
                    'mat': mn, 'alpha': bool(mat and mat.blend_method in ('BLEND', 'CLIP', 'HASHED'))})
    bm.free()
print('WH islands', len(isl))

# ---------------------------------------------------------------- corners: the tyre (largest Y/Z-square outboard island) sets
# each corner's centre, radius R and outer face. --axles overrides the centres only.
L = max(i['max'].y for i in isl) - min(i['min'].y for i in isl)
cand = {}
for i in isl:
    dy, dz = i['max'].y - i['min'].y, i['max'].z - i['min'].z
    cx, cy, cz = [(i['min'][k] + i['max'][k]) / 2 for k in range(3)]
    if 0.45 < dy < 1.05 and 0.9 < dy / max(dz, 1e-6) < 1.1 and abs(cx) > 0.4 and cz < 0.7:
        key = ('front' if cy < 0 else 'rear', 'right' if cx < 0 else 'left')
        if key not in cand or dy > cand[key]['R'] * 2:
            xo = max(abs(i['min'].x), abs(i['max'].x))
            cand[key] = {'y': cy, 'z': cz, 'R': dy / 2, 'xout': xo, 'xin': xo - 0.45}   # tyre islands are often only the sidewall: search 45 cm inboard
if '--axles' in opt:
    fy, fz, ry, rz = map(float, opt['--axles'].split(','))
    for k, c in cand.items():
        c['y'], c['z'] = (fy, fz) if k[0] == 'front' else (ry, rz)
if not cand:
    raise SystemExit('ERR no tyre-like islands found: check scale (metres) and orientation (front -Y)')
for ax in ('front', 'rear'):     # mirror a missing side
    for s, o_ in (('right', 'left'), ('left', 'right')):
        if (ax, s) not in cand and (ax, o_) in cand: cand[(ax, s)] = dict(cand[(ax, o_)])
AX = {ax: (c['y'], c['z']) for (ax, s), c in cand.items()}
print('WH corners', {'%s-%s' % k: {kk: round(v, 3) for kk, v in c.items()} for k, c in sorted(cand.items())}, 'car length %.2f' % L)

# ---------------------------------------------------------------- features + rules
def feats(i, ay, az):
    rad = [math.hypot(c.y - ay, c.z - az) for c in i['co']]
    bins = {int((math.degrees(math.atan2(c.z - az, c.y - ay)) + 180) // 30) % 12 for c in i['co']}
    return {'rmin': min(rad), 'rmax': max(rad), 'cover': len(bins), 'xw': i['max'].x - i['min'].x,
            'xmid': (i['min'].x + i['max'].x) / 2, 'flat_x': i['nx'] / max(i['area'], 1e-9), 'area': i['area']}

wheels = {}   # (axle, side) -> islands
for i in isl:
    cx, cy, cz = [(i['min'][k] + i['max'][k]) / 2 for k in range(3)]
    key = ('front' if cy < (AX['front'][0] + AX['rear'][0]) / 2 else 'rear', 'right' if cx < 0 else 'left') \
        if len(AX) == 2 else (next(iter(AX)), 'right' if cx < 0 else 'left')
    c = cand.get(key)
    if not c: continue
    f = feats(i, c['y'], c['z'])
    xa = (min(abs(i['min'].x), abs(i['max'].x)), max(abs(i['min'].x), abs(i['max'].x)))
    if f['rmax'] > 1.03 * c['R'] or xa[1] < c['xin'] - 0.05 or xa[0] > c['xout'] + 0.02:
        continue                                                     # body, not wheel
    f['x_in_from_face'] = c['xout'] - xa[1]                          # how far the island stays inboard of the tyre face
    i['f'] = f
    wheels.setdefault(key, []).append(i)

for key, items in wheels.items():
    c = cand[key]; R = c['R']
    for i in items:
        f = i['f']; h = hint(i['mat']); band = f['rmax'] - f['rmin']; inboard = f['x_in_from_face']
        if f['rmax'] > 0.9 * R and f['rmin'] > 0.55 * R: cls, why = 'tyre', 'outer band (tread / sidewall)'
        elif i['alpha'] or h == 'decal': cls, why = 'decal', 'alpha material or decal name'
        elif f['cover'] <= 6 and band > 0.1 * R and f['rmin'] > 0.2 * R and f['rmax'] < 0.85 * R and inboard > 0.03:
            cls, why = 'caliper', 'thick partial arc, inboard of the spokes'
        elif f['cover'] == 12 and f['flat_x'] > 0.6 and f['xw'] < 0.06 and f['rmax'] < 0.8 * R and inboard > 0.04:
            cls, why = 'disc', 'flat full annulus, inboard of the spokes'
        elif f['rmax'] <= 0.9 * R: cls, why = 'rim', 'inside the tyre (spokes, lip, barrel, hub, nuts)'
        else: cls, why = 'unknown', 'no rule matched'
        if h and h != cls and h != 'decal':
            if cls in ('unknown', 'rim') and h in ('disc', 'caliper', 'tyre'):
                why += '; material name says %s -> %s' % (h, h); cls = h
            else:
                why += '; material name says %s (kept geometry class)' % h
        i['class'], i['why'] = cls, why

# ---------------------------------------------------------------- output
rows = []
for key, items in sorted(wheels.items()):
    summ = {}
    for i in items:
        if 'class' not in i: continue
        summ.setdefault(i['class'], [0, 0]); summ[i['class']][0] += 1; summ[i['class']][1] += len(i['faces'])
        rows.append({'axle': key[0], 'side': key[1], 'object': i['object'], 'material': i['mat'], 'class': i['class'],
                     'why': i['why'], 'faces': i['faces'],
                     'features': {k: round(v, 4) if isinstance(v, float) else v for k, v in i['f'].items()}})
    print('WH %s-%s' % key, {k: '%d islands / %d faces' % tuple(v) for k, v in sorted(summ.items())})
json.dump({'axles': AX, 'islands': rows}, open(OUT, 'w', encoding='utf-8'))
print('WH wrote', OUT, len(rows), 'islands')

# ---------------------------------------------------------------- optional render
if '--render' in opt:
    COL = {'tyre': (0.15, 0.15, 0.15), 'rim': (0.1, 0.35, 1.0), 'disc': (1.0, 0.5, 0.0), 'caliper': (1.0, 0.0, 0.0),
           'decal': (0.0, 1.0, 0.2), 'unknown': (1.0, 0.0, 1.0)}
    mats = {}
    for k, c in COL.items():
        m = bpy.data.materials.new('WHCLS_' + k); m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = 0.6
        mats[k] = m
    for o in bpy.data.objects:   # unclassified faces -> light grey
        if o.type == 'MESH':
            g = bpy.data.materials.new('WHCLS_other'); g.use_nodes = True
            g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.7, 0.7, 0.7, 1)
            o.data.materials.clear(); o.data.materials.append(g)
            for k in COL: o.data.materials.append(mats[k])
            for p in o.data.polygons: p.material_index = 0
    idx = {k: n + 1 for n, k in enumerate(COL)}
    for r in rows:
        polys = bpy.data.objects[r['object']].data.polygons
        for fi in r['faces']: polys[fi].material_index = idx[r['class']]
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 900
    w = bpy.data.worlds.new('WH'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.5; sc.world = w
    cam = bpy.data.objects.new('WHcam', bpy.data.cameras.new('WHcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'
    for ax, (ay, az) in AX.items():
        items = wheels.get((ax, 'right'), [])
        if not items: continue
        x_out = min(i['min'].x for i in items)
        cam.location = (x_out - 2.0, ay, az); cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
        cam.data.ortho_scale = 2.4 * max(i['f']['rmax'] for i in items)
        sc.render.filepath = '%s_%s_right.png' % (opt['--render'], ax)
        bpy.ops.render.render(write_still=True); print('WH render', sc.render.filepath)
