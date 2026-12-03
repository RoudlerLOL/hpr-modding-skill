"""Tell the lights apart on a source car: every lamp island gets a number, a suggested role, an HPR light channel and a preset.
Usage: blender -b <source.blend> --python classify_lamps.py -- <out.json> [--materials a,b,...] [--render <outprefix>] [--all-sides]
Read-only on the blend. Assumes metres, front at -Y. Candidates: materials whose name looks like a light (light, lamp, led, drl,
indicator, turn, brake, tail, head, reverse, fog, bulb, reflector, emiss...), materials with emission, or --materials.
Per island: zone (front / rear / side) + colour sampled from its base-colour texture at its UVs (white / red / amber / grey / dark).
Roles and channels (LightmapLights: R = brake, G = headlight/running, B = reverse):
  headlight G, drl G, tail G (red glow, on with the lights), brake R, third_brake R, reverse B, indicator / side_repeater / housing none.
  Tail and brake are SEPARATE unless the model uses one element for both (then tail_brake R+G): confirm from the render, or ask.
  cover_glass (clear lamp glass) and red_tail_glass are glass materials, not lamps.
These are SUGGESTIONS. Check the numbered renders (<prefix>_front.png, <prefix>_rear.png, cover glass hidden) and correct the
JSON roles before building. Labels are drawn for the right side (x <= 0) and the centre only, to keep the renders readable."""
import bpy, bmesh, sys, json, math, re, colorsys
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
opt = {}
for k in range(1, len(argv)):
    if argv[k].startswith('--'):
        opt[argv[k]] = argv[k + 1] if k + 1 < len(argv) and not argv[k + 1].startswith('--') else True
LIGHT_RX = re.compile(r'light|lamp|led|drl|indicat|blinker|turn|signal|brake|stop|revers|tail|head|fog|bulb|reflector|emiss|lumi', re.I)
GLASS_RX = re.compile(r'glass|window|lens_?cover|cover', re.I)
explicit = set(opt['--materials'].split(',')) if isinstance(opt.get('--materials'), str) else set()

def bsdf(m):
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes and m.node_tree else None

def upstream_image(sock, depth=0):
    if depth > 5 or not sock.is_linked: return None
    n = sock.links[0].from_node
    if n.type == 'TEX_IMAGE' and n.image: return n.image
    for s in n.inputs:
        im = upstream_image(s, depth + 1)
        if im: return im
    return None

def is_emissive(m):
    b = bsdf(m)
    if not b: return False
    es = b.inputs.get('Emission Strength'); ec = b.inputs.get('Emission') or b.inputs.get('Emission Color')
    if ec is not None and ec.is_linked: return True
    return bool(es and es.default_value > 0 and ec is not None and max(ec.default_value[:3]) > 0.05)

def is_glass(m):
    b = bsdf(m)
    tr = b.inputs.get('Transmission') or b.inputs.get('Transmission Weight') if b else None
    al = b.inputs.get('Alpha') if b else None
    return bool(GLASS_RX.search(m.name) or (tr is not None and tr.default_value > 0.4) or
                (al is not None and not al.is_linked and al.default_value < 0.6))

PIX = {}
def sampler(m):
    b = bsdf(m); im = upstream_image(b.inputs['Base Color']) if b else None
    if im is None:
        c = b.inputs['Base Color'].default_value[:3] if b else m.diffuse_color[:3]
        return lambda u, v: c
    if im.name not in PIX:
        W, H = im.size
        if W == 0: return lambda u, v: (0.5, 0.5, 0.5)
        a = np.empty(W * H * 4, dtype=np.float32); im.pixels.foreach_get(a); PIX[im.name] = (a.reshape(H, W, 4), W, H)
    a, W, H = PIX[im.name]
    return lambda u, v: tuple(a[min(H - 1, max(0, int((v % 1) * H))), min(W - 1, max(0, int((u % 1) * W))), :3])

cands = {m.name for m in bpy.data.materials if m.name in explicit or LIGHT_RX.search(m.name) or is_emissive(m)}
print('LT candidate materials', len(cands), sorted(cands)[:40])

# car extents
ys = []; zs = []
for o in bpy.data.objects:
    if o.type == 'MESH':
        for c in o.bound_box:
            w = o.matrix_world @ __import__('mathutils').Vector(c); ys.append(w.y); zs.append(w.z)
YMIN, YMAX, ZMAX = min(ys), max(ys), max(zs); L = YMAX - YMIN

isl = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    names = [s.material.name if s.material else '' for s in o.material_slots]
    if not any(n in cands for n in names): continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    seen = set()
    for f0 in bm.faces:
        if f0.index in seen or f0.material_index >= len(names) or names[f0.material_index] not in cands: continue
        mi = f0.material_index; st = [f0]; seen.add(f0.index); fs = []
        while st:   # island = linked faces with the same material
            f = st.pop(); fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen and g.material_index == mi: seen.add(g.index); st.append(g)
        m = bpy.data.materials[names[mi]]; smp = sampler(m)
        cols, wts = [], []
        for f in fs:
            if uvl is not None:
                u = sum(l[uvl].uv.x for l in f.loops) / len(f.loops); v = sum(l[uvl].uv.y for l in f.loops) / len(f.loops)
                cols.append(smp(u, v))
            else:
                cols.append(smp(0, 0))
            wts.append(f.calc_area())
        w = np.array(wts) + 1e-12; c = (np.array(cols) * w[:, None]).sum(0) / w.sum()
        co = [v.co for f in fs for v in f.verts]
        mn = [min(p[k] for p in co) for k in range(3)]; mx = [max(p[k] for p in co) for k in range(3)]
        step = max(1, len(fs) // 12)
        isl.append({'object': o.name, 'material': m.name, 'faces': [f.index for f in fs], 'min': mn, 'max': mx,
                    'centre': [(a + b) / 2 for a, b in zip(mn, mx)], 'area': float(w.sum()), 'colour': [float(x) for x in c],
                    'glass': is_glass(m), '_pts': [tuple(f.calc_center_median()) for f in fs[::step]]})
    bm.free()

def colour_class(c):
    h, s, v = colorsys.rgb_to_hsv(*[max(0.0, min(1.0, x)) for x in c]); h *= 360
    if v < 0.12: return 'dark'
    if s < 0.22: return 'white' if v > 0.5 else 'grey'
    if h < 18 or h > 330: return 'red'
    if h < 55: return 'amber'
    return 'tinted'

CH = {'headlight': 'G', 'drl': 'G', 'tail': 'G (red glow)', 'brake': 'R', 'tail_brake': 'R+G', 'third_brake': 'R', 'reverse': 'B', 'indicator': 'none',
      'side_repeater': 'none', 'housing': 'none', 'cover_glass': 'glass', 'red_tail_glass': 'glass', 'unknown': '?'}
PRESET = {'headlight': 'lit_lamp', 'drl': 'lit_lamp', 'tail': 'taillight_red channel G', 'brake': 'taillight_red channel R', 'tail_brake': 'taillight_red channel RG', 'third_brake': 'taillight_red channel R',
          'reverse': 'lit_lamp_reverse', 'indicator': 'unlit_lamp', 'side_repeater': 'unlit_lamp', 'housing': 'unlit_lamp',
          'cover_glass': 'headlight_glass', 'red_tail_glass': 'red_tail_glass', 'unknown': '-'}
# glass in front of a lamp decides its colour when the lamp texture itself is white/grey (common: clear lamp behind red glass)
from mathutils import Vector
def glass_tint(m):
    b = bsdf(m); c = b.inputs['Base Color'].default_value[:3] if b else m.diffuse_color[:3]
    im = upstream_image(b.inputs['Base Color']) if b else None
    if im is not None and im.size[0]:
        smp = sampler(m); c = smp(0.5, 0.5)
    cc = colour_class(c)
    if re.search(r'red|tail|rear|brake', m.name, re.I) and cc not in ('amber',): cc = 'red'
    if re.search(r'amber|orange|indicat|turn|blink', m.name, re.I): cc = 'amber'
    return cc
GT = {m.name: glass_tint(m) for m in bpy.data.materials if bsdf(m) and is_glass(m)}
dg = bpy.context.evaluated_depsgraph_get(); sc0 = bpy.context.scene
def glass_in_front(i, d):
    votes = {}
    for p in i['_pts']:
        org = Vector(p) + d * 0.002
        for _ in range(3):   # pass through up to 3 surfaces
            hit, loc, nrm, fi, ob, _m = sc0.ray_cast(dg, org, d, distance=0.2)
            if not hit: break
            slots = ob.material_slots; me = ob.evaluated_get(dg).data
            mi = me.polygons[fi].material_index if fi < len(me.polygons) else 0
            mn = slots[mi].material.name if mi < len(slots) and slots[mi].material else ''
            if mn in GT: votes[GT[mn]] = votes.get(GT[mn], 0) + 1; break
            org = loc + d * 0.002
    return max(votes, key=votes.get) if votes else None

for i in isl:
    cy, cz = i['centre'][1], i['centre'][2]
    zone = 'front' if cy < YMIN + 0.3 * L else 'rear' if cy > YMAX - 0.3 * L else 'side'
    cc = colour_class(i['colour'])
    ext = sorted(b - a for a, b in zip(i['min'], i['max']))
    thin = ext[2] > 6 * max(ext[1], 0.005)
    d = Vector((0, -1, 0)) if zone == 'front' else Vector((0, 1, 0)) if zone == 'rear' else Vector((-1 if i['centre'][0] < 0 else 1, 0, 0))
    gl = None if i['glass'] else glass_in_front(i, d)
    i['glass_in_front'] = gl
    seen_as = cc if cc in ('red', 'amber') else (gl if gl in ('red', 'amber') and cc in ('white', 'grey') else cc)
    if i['glass']: role = 'red_tail_glass' if glass_tint(bpy.data.materials[i['material']]) == 'red' else 'cover_glass'
    elif cc == 'dark': role = 'housing'
    elif zone == 'front':
        role = {'white': 'drl' if thin else 'headlight', 'amber': 'indicator', 'grey': 'housing', 'red': 'indicator'}.get(seen_as, 'unknown')
    elif zone == 'rear':
        role = {'red': 'tail', 'white': 'reverse', 'amber': 'indicator', 'grey': 'housing'}.get(seen_as, 'unknown')
        if role == 'tail' and re.search(r'brake|stop', i['material'], re.I): role = 'brake'
    else:
        role = {'amber': 'side_repeater', 'dark': 'housing', 'grey': 'housing'}.get(seen_as, 'unknown')
    if gl and seen_as != cc: i['note'] = 'texture %s, seen through %s glass' % (cc, gl)
    if role == 'housing' and cc == 'grey': i['note'] = 'grey: chrome ring/bezel or an unlit lamp texture - check the render'
    i.pop('_pts', None)
    i.update(zone=zone, colour_class=cc, role=role)

# third brake light: the highest lit rear lamp that crosses the centre line, if other tail lamps sit below it
rear_lit = [i for i in isl if i['zone'] == 'rear' and i['role'] in ('tail', 'brake', 'reverse', 'unknown')]
cross = [i for i in rear_lit if i['min'][0] < 0 < i['max'][0]]
tails = [i for i in isl if i['zone'] == 'rear' and i['role'] in ('tail', 'brake')]
if cross and tails:
    top = max(cross, key=lambda i: i['centre'][2])
    if any(t is not top and t['centre'][2] < top['min'][2] for t in tails):
        top['note'] = (top.get('note', '') + '; highest centre lamp -> third brake').strip('; ')
        top['role'] = 'third_brake'
for i in isl:
    i['channel'], i['preset'] = CH[i['role']], PRESET[i['role']]

isl.sort(key=lambda i: (i['zone'], -i['area']))
for k, i in enumerate(isl): i['k'] = k
summary = {}
for i in isl: summary.setdefault((i['zone'], i['role']), [0, 0]); summary[(i['zone'], i['role'])][0] += 1; summary[(i['zone'], i['role'])][1] += len(i['faces'])
for (z, r), (n, f) in sorted(summary.items()): print('LT %-5s %-15s %-5s islands %4d faces %6d' % (z, r, CH[r], n, f))
json.dump({'roles_channels': CH, 'islands': [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in i.items()} for i in isl]},
          open(OUT, 'w', encoding='utf-8'))
print('LT wrote', OUT, len(isl), 'islands')

# ---------------------------------------------------------------- numbered renders
if '--render' in opt:
    RC = {'headlight': (1, 1, 1), 'drl': (0.6, 0.9, 1), 'tail': (1, 0, 0), 'brake': (1, 0.3, 0), 'tail_brake': (1, 0, 0), 'third_brake': (1, 0, 0.5), 'reverse': (0.2, 0.5, 1),
          'indicator': (1, 0.55, 0), 'side_repeater': (1, 0.8, 0), 'housing': (0.12, 0.12, 0.12), 'unknown': (1, 0, 1)}
    def emit(name, c):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = 1.5
        o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs[0]); return m
    grey = bpy.data.materials.new('LT_other'); grey.use_nodes = True
    grey.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.45, 0.45, 0.45, 1)
    rm = {r: emit('LT_' + r, c) for r, c in RC.items()}
    by_obj = {}
    for i in isl: by_obj.setdefault(i['object'], []).append(i)
    glass_mats = {m.name for m in bpy.data.materials if bsdf(m) and is_glass(m)}
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        old = [s.material.name if s.material else '' for s in o.material_slots]
        drop = [p.index for p in o.data.polygons if p.material_index < len(old) and old[p.material_index] in glass_mats]
        o.data.materials.clear(); o.data.materials.append(grey)
        for r in RC: o.data.materials.append(rm[r])
        idx = {r: n + 1 for n, r in enumerate(RC)}
        for p in o.data.polygons: p.material_index = 0
        for i in by_obj.get(o.name, []):
            if i['role'] in idx:
                for fi in i['faces']: o.data.polygons[fi].material_index = idx[i['role']]
        if drop:   # hide every glass face so the lamps behind are visible
            bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[k] for k in drop], context='FACES'); bm.to_mesh(o.data); bm.free()
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    wd = bpy.data.worlds.new('LT'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[1].default_value = 1.2; sc.world = wd
    cam = bpy.data.objects.new('LTcam', bpy.data.cameras.new('LTcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.4
    tmat = emit('LT_text', (1, 1, 0))
    texts = []
    for view, sign in (('front', -1), ('rear', 1)):
        for t in texts: bpy.data.objects.remove(t)
        texts = []
        sel = [i for i in isl if i['zone'] == view and i['role'] not in ('cover_glass', 'red_tail_glass')]
        if not sel: continue
        zc = sum(i['centre'][2] for i in sel) / len(sel)
        cam.location = (0, (YMIN - 5) if view == 'front' else (YMAX + 5), zc)
        cam.rotation_euler = (math.radians(90), 0, 0 if view == 'front' else math.pi)
        side = [i for i in sel if i['centre'][0] <= 0.02 or '--all-sides' in opt]
        lit = sorted([i for i in side if i['role'] != 'housing'], key=lambda i: -i['area'])[:30]
        hous = sorted([i for i in side if i['role'] == 'housing'], key=lambda i: -i['area'])[:6]
        for i in lit + hous:
            cu = bpy.data.curves.new('LTt%d' % i['k'], 'FONT'); cu.body = str(i['k']); cu.size = 0.035; cu.align_x = 'CENTER'
            t = bpy.data.objects.new('LTt%d' % i['k'], cu); t.data.materials.append(tmat); sc.collection.objects.link(t)
            t.location = (i['centre'][0], i['min'][1] - 0.05 if view == 'front' else i['max'][1] + 0.05, i['centre'][2])
            t.rotation_euler = (math.radians(90), 0, 0 if view == 'front' else math.pi); texts.append(t)
        sc.render.filepath = '%s_%s.png' % (opt['--render'], view)
        bpy.ops.render.render(write_still=True); print('LT render', sc.render.filepath)
