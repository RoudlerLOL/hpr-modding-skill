"""Tell every glass panel apart and give each kind its OWN material (never fuse windscreen / windows / lamp glass / reflectors).
Usage: blender -b <file.blend> --python classify_glass.py -- [--out work\\glass.json] [--render <prefix>] [--assign] [--save]
Glass = faces on materials with a Glass shader, or named/looking like glass (glass/window/lens/cover, transmission, alpha).
Each connected panel (linked faces, same material) is classified by where it is, which way it faces and its tint:
  windscreen      big panel crossing the centre line, front of the cabin, facing forward/up
  engine_glass    flat, upward-facing panel(s) behind the cabin (mid-engine engine cover, often split left/right)
                  -> the headlight-glass values (clear lamp/housing glass)
  rear_window     upright panel(s) behind the cabin (rear screen / bulkhead window)
  side_windows    facing sideways (|normal.x| > 0.55) at window height
  headlight_glass small panel in the front lamp zone (front 25 %, below the bonnet line)
  red_tail_glass  red-tinted panel in the rear lamp zone;  clear tail glass -> headlight_glass values (clear lamp cover)
  reflector       small (< 0.012 m2), low, red/amber panel away from the tail lamps -> unlit (never glows)
  unknown         anything else: look at the render
Prints GLASS lines (per panel and per material: a material holding two roles is FUSED). --render: front/side/rear views
coloured by role (windscreen cyan, side blue, rear window purple, headlight yellow, red tail red, reflector orange).
--assign: moves every panel onto a material of its own role (made with apply_preset.py), so roles are never shared."""
import bpy, bmesh, os, sys, re, json, math, runpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
GLASS_RX = re.compile(r'glass|window|windscreen|windshield|lens|cover|clear', re.I)
# ALL cabin glass (windscreen, side, rear, front windows) is ONE material with the windscreen values (the lighter 'side_windows'
# values render opaque in game). Clear lamp glass (+ engine-bay glass) is one material; red tail glass and reflectors their own.
ROLE_PRESET = {'windscreen': 'windscreen', 'side_windows': 'windscreen', 'rear_window': 'windscreen', 'engine_glass': 'headlight_glass',
               'headlight_glass': 'headlight_glass', 'red_tail_glass': 'red_tail_glass', 'reflector': 'unlit_lamp'}

def is_glass(m):
    if m is None: return False
    if 'Glass' in (m.get('shader_type') or ''): return True
    if m.get('shader_type'): return False
    if GLASS_RX.search(m.name): return True
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
    if b is None: return False
    tr = b.inputs.get('Transmission') or b.inputs.get('Transmission Weight'); al = b.inputs.get('Alpha')
    return bool((tr is not None and tr.default_value > 0.4) or (al is not None and not al.is_linked and al.default_value < 0.6))

def tint(m):
    if m.get('mGlassColour'):
        c = list(m['mGlassColour'])[:3]
    else:
        im = H.base_image(m); st = H.image_stats(im) if im is not None else None
        c = st[:3] if st else H.base_colour(m)[:3]
    r, g, b = c
    if r > 0.15 and r > 2 * g and r > 2 * b: return 'red'
    if r > 0.3 and g > 0.12 and b < 0.5 * g and r > 1.3 * g: return 'amber'
    if re.search(r'red|tail|rear|brake', m.name, re.I) and not re.search(r'clear', m.name, re.I): return 'red'
    return 'clear'

meshes = H.collection_meshes(H.sub('_Graphics')) or [o for o in bpy.context.scene.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
YMIN, YMAX = min(p.y for p in pts), max(p.y for p in pts); ZMIN, ZMAX = min(p.z for p in pts), max(p.z for p in pts); L = YMAX - YMIN
panels = []
for o in meshes:
    slots = [s.material for s in o.material_slots]
    gidx = {i for i, m in enumerate(slots) if is_glass(m)}
    if not gidx: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    mw = o.matrix_world; n3 = mw.inverted().transposed().to_3x3()
    for mi in gidx:
        for isl in H.islands(bm, [f for f in bm.faces if f.material_index == mi]):
            a = sum(f.calc_area() for f in isl) * abs(mw.determinant()) ** (2 / 3)
            if a < 1e-5: continue
            vs = [mw @ v.co for f in isl for v in f.verts]
            mn = Vector([min(p[i] for p in vs) for i in range(3)]); mx = Vector([max(p[i] for p in vs) for i in range(3)]); c = (mn + mx) / 2
            n = sum(((n3 @ f.normal) * f.calc_area() for f in isl), Vector()); n = n.normalized() if n.length else Vector((0, 0, 1))
            m = slots[mi]; t = tint(m)
            front = c.y < YMIN + 0.25 * L; rear = c.y > YMAX - 0.25 * L; cabin_z = c.z > ZMIN + 0.55 * (ZMAX - ZMIN)
            crosses = mn.x < -0.05 and mx.x > 0.05
            if crosses and cabin_z and a > 0.25 and c.y < (YMIN + YMAX) / 2: role = 'windscreen'
            elif c.y >= (YMIN + YMAX) / 2 and cabin_z and n.z > 0.7 and a > 0.02: role = 'engine_glass'   # flat engine-cover glass (mid-engine), often split L/R
            elif c.y >= (YMIN + YMAX) / 2 and cabin_z and abs(n.y) > 0.6 and a > 0.03: role = 'rear_window'
            elif abs(n.x) > 0.55 and cabin_z and a > 0.05: role = 'side_windows'
            elif rear and t in ('red', 'amber') and a < 0.012 and c.z < ZMIN + 0.45 * (ZMAX - ZMIN): role = 'reflector'
            elif rear and t == 'red': role = 'red_tail_glass'
            elif (front or rear) and not cabin_z: role = 'headlight_glass'
            elif t == 'red': role = 'red_tail_glass'
            else: role = 'unknown'
            panels.append({'object': o.name, 'material': m.name, 'faces': [f.index for f in isl], 'role': role, 'tint': t,
                           'area': round(a, 4), 'centre': [round(x, 3) for x in c], 'normal': [round(x, 2) for x in n]})
    bm.free()

# reflectors sitting right on a tail lamp are part of it: only far-away small red panels stay reflectors
tails = [p for p in panels if p['role'] == 'red_tail_glass']
for p in panels:
    if p['role'] == 'reflector' and any((Vector(p['centre']) - Vector(t['centre'])).length < 0.08 for t in tails): p['role'] = 'red_tail_glass'
summary = {}
for p in panels: summary.setdefault(p['role'], [0, 0.0]); summary[p['role']][0] += 1; summary[p['role']][1] += p['area']
for r, (n, a) in sorted(summary.items()): print('GLASS %-16s panels %4d  area %.3f m2' % (r, n, a))
bymat = {}
for p in panels: bymat.setdefault(p['material'], set()).add(p['role'])
fused = {m: sorted(r) for m, r in bymat.items() if len({ROLE_PRESET[x] for x in r - {'unknown'}}) > 1}   # same preset = same values: sharing is fine
for m, r in fused.items(): print('GLASS FUSED material %s holds %s -> run with --assign' % (m, ' + '.join(r)))
if not fused: print('GLASS no material mixes glass roles')
cabin = {p['material'] for p in panels if p['role'] in ('windscreen', 'side_windows', 'rear_window')}
print('GLASS cabin glass materials: %d %s' % (len(cabin), sorted(cabin)))
for m in sorted(cabin):
    mm = bpy.data.materials.get(m)
    if mm is not None and mm.get('shader_type') and mm.get('hpr_preset') != 'windscreen':
        print('GLASS CABIN-VALUES material %s holds cabin glass but is not on the windscreen values (%s)' % (m, mm.get('hpr_preset')))
out = flags.get('--out') if isinstance(flags.get('--out'), str) else None
if out: json.dump({'panels': panels, 'fused': fused}, open(out, 'w', encoding='utf-8')); print('GLASS wrote', out)

if '--assign' in flags:
    role_mat = {}; preset_mat = {}
    for role in sorted({p['role'] for p in panels} - {'unknown'}):
        pr = ROLE_PRESET[role]
        if pr not in preset_mat:   # ONE material per preset: all cabin glass shares one, all clear lamp glass shares one
            nm = H.new_hex_id(); bpy.data.materials.new(nm)
            sys.argv = sys.argv[:sys.argv.index('--') + 1] + [pr, nm]
            runpy.run_path(os.path.join(H.HERE, 'apply_preset.py'), run_name='__main__')
            preset_mat[pr] = bpy.data.materials[nm]   # apply_preset swaps the material but keeps the (hex) name
        role_mat[role] = preset_mat[pr]
    for p in panels:
        if p['role'] == 'unknown': continue
        o = bpy.data.objects[p['object']]; mat = role_mat[p['role']]
        if mat.name not in [s.name for s in o.material_slots]: o.data.materials.append(mat)
        mi = [s.name for s in o.material_slots].index(mat.name)
        for fi in p['faces']: o.data.polygons[fi].material_index = mi
    for role, mat in role_mat.items(): print('FIX glass %-16s -> own material %s (%s preset)' % (role, mat.name, ROLE_PRESET[role]))
    if summary.get('unknown'): print('NOTE %d unknown panel(s) left as they were: check the render' % summary['unknown'][0])
    H.save(flags)

if isinstance(flags.get('--render'), str):
    COL = {'windscreen': (0, 1, 1), 'side_windows': (0.1, 0.3, 1), 'rear_window': (0.6, 0.2, 1), 'engine_glass': (0.8, 1, 0.4), 'headlight_glass': (1, 1, 0),
           'red_tail_glass': (1, 0, 0), 'reflector': (1, 0.5, 0), 'unknown': (1, 0, 1)}
    grey = bpy.data.materials.new('G_other'); grey.diffuse_color = (0.35, 0.35, 0.35, 1)
    cm = {}
    for r, c in COL.items(): m = bpy.data.materials.new('G_' + r); m.diffuse_color = (*c, 1); cm[r] = m
    for o in meshes:
        o.data.materials.clear(); o.data.materials.append(grey)
        for r in COL: o.data.materials.append(cm[r])
        for pl in o.data.polygons: pl.material_index = 0
    idx = {r: i + 1 for i, r in enumerate(COL)}
    for p in panels:
        polys = bpy.data.objects[p['object']].data.polygons
        for fi in p['faces']: polys[fi].material_index = idx[p['role']]
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'
    sc.render.resolution_x, sc.render.resolution_y = 1400, 800
    cam = bpy.data.objects.new('Gcam', bpy.data.cameras.new('Gcam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(L, 2.4) * 1.15
    ctr = Vector((0, (YMIN + YMAX) / 2, (ZMIN + ZMAX) / 2))
    for view, dirn in (('front34', Vector((-1, -1, 0.7))), ('rear34', Vector((1, 1, 0.7))), ('side', Vector((-1, 0, 0.05)))):
        cam.location = ctr + dirn.normalized() * 8
        cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = '%s_glass_%s.png' % (flags['--render'], view); bpy.ops.render.render(write_still=True); print('GLASS render', sc.render.filepath)
