"""Build the 1996 Porsche 911 GT1 Le Mans #6 (Sketchfab/AC model, GT1_as_sent.blend) into the vanilla Porsche 959 1111341 HPR structure.
Run: blender -b GT1_as_sent.blend --python build_gt1.py -- <donor.blend> <one1_ref.blend> <huracan_ref.blend> <f1_donor.blend> <out.blend> <texdir>
User (2026-11-30): livery variant only, real stats. Defaults carried from the F1 GTR / TVR (user away): lit lamps = their own texture brightened
v^0.1 (headlights G x5, tail/brake R+G x5, reverse B x8), indicators unlit; model's own wheels with motion-blurred tyre; no plate (race car,
no recess); all effects kept. Lessons: livery on Livery_Wrap (never ColourOverride); wheel decals (caliper badge) ride with the wheel parts;
calipers >= 20 mm behind the spokes (measured on the spokes only); discs darkened (TVR: too bright); Mapping nodes baked; whole-tile UV shift;
the livery is split over two identical materials (one material > 65535 vertices otherwise)."""
import bpy, bmesh, math, os, sys, collections
import numpy as np
from mathutils import Vector, Matrix, kdtree

donor_path, one1_path, hur_path, f1_path, out_path, texdir = sys.argv[sys.argv.index('--') + 1:][:6]
os.makedirs(texdir, exist_ok=True)
SLOT = '1111341'; STEER_BONE = 'Sensor_009'; PFX = 'GT_'
STEER_BOX = ((0.07, 0.43), (-0.16, -0.02), (0.44, 0.78))
LIB = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC', 'Texture')
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print('BUILD', s)

DROP_MATS = {'blur_rim.001', 'blur_lip.001'}
WHEEL_MATS = {'tyre.001': 'Tyre', 'rim.001': 'Rim', 'inner_rim.001': 'Rim', 'outer_rim.001': 'Rim', 'wheel_black.001': 'Rim',
              'rotor.001': 'BrakeDisc', 'caliper.001': 'Caliper', 'badge.001': 'Caliper'}
def mname(o): return o.data.materials[0].name
src_all = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and len(o.data.polygons)]
src_meshes = [o for o in src_all if mname(o) not in DROP_MATS]
body_src = [o for o in src_meshes if mname(o) not in WHEEL_MATS]
def by_mat(n): return next(o for o in src_all if mname(o) == n)
log('source meshes %d, dropped %s' % (len(src_meshes), sorted(DROP_MATS)))
SRC_P, SRC_F, SRC_N = [], [], []
for o in src_meshes:
    me = o.data; me.calc_normals_split(); mw = o.matrix_world; it = mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        fn = (it @ p.normal).normalized()
        for li in p.loop_indices:
            SRC_P.append(mw @ me.vertices[me.loops[li].vertex_index].co); SRC_F.append(fn); SRC_N.append((it @ me.loops[li].normal).normalized())
SRC_KD = kdtree.KDTree(len(SRC_P))
for i, p in enumerate(SRC_P): SRC_KD.insert(p, i)
SRC_KD.balance()
def base_image(mat):
    ims = [n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'baseColor' in n.image.name]
    return ims[0] if ims else None
def bsdf_colour(mat):
    b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); return list(b.inputs['Base Color'].default_value)[:3]
def alpha_linked(mat):
    b = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); return b is not None and b.inputs['Alpha'].is_linked
def uv_layer_for(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'UVMAP' and any(l.to_node.type == 'TEX_IMAGE' and l.to_node.image and 'baseColor' in l.to_node.image.name for l in n.outputs[0].links):
            return n.uv_map
    return None
def uv_mapping(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'MAPPING' and any(l.to_node.type == 'TEX_IMAGE' and l.to_node.image and 'baseColor' in l.to_node.image.name for l in n.outputs[0].links):
            return Vector(n.inputs['Location'].default_value[:2]), Vector(n.inputs['Scale'].default_value[:2])
    return None

# ------------------------------------------------------------------ donor + references
REF = {'INTERIOR_TEX': '15_69_0E_0A', 'GRILLE': '1A_09_F7_7F', 'GLASS_WINDOWS': '94_F0_26_63', 'GLASS_LAMP_CLEAR': 'A0_7B_8F_C0',
       'LAMP': '31_74_DA_CD', 'RIM': 'C8_C2_64_F5'}
HUR = {'WINDSCREEN': '36_73_19_B3', 'MIRROR': '49_7A_69_73', 'TRIM_BLACK': '57_3B_10_C4'}
with bpy.data.libraries.load(donor_path) as (s_, d_):
    d_.collections = ['VEH_%s_MS' % SLOT]
veh = d_.collections[0]; bpy.context.scene.collection.children.link(veh)
for path, dct in ((one1_path, REF), (hur_path, HUR)):
    with bpy.data.libraries.load(path) as (s_, d_):
        d_.materials = sorted(set(dct.values()))
ref = {k: bpy.data.materials[v] for k, v in list(REF.items()) + list(HUR.items())}
def coll(suffix): return next(c for c in bpy.data.collections if c.name == SLOT + suffix)
gcol, wcol, skcol = coll('_Graphics'), coll('_Wheels'), coll('_Skeleton')
donor_mats = {s.material for c in [veh] + list(veh.children_recursive) for o in c.objects if o.type == 'MESH' for s in o.material_slots if s.material}
def tex_of(m, node): n = m.node_tree.nodes.get(node); return n.image.name if n is not None and n.image else None
wrap = next((m for m in donor_mats if str(m.get('shader_type', '')).endswith('Livery_Wrap')), None)
if wrap is None:
    with bpy.data.libraries.load(f1_path) as (s_, d_):
        d_.materials = ['76_36_94_BD']
    wrap = d_.materials[0]; log('Viper has no Livery_Wrap paint: using the stock F1 76_36_94_BD values')
ref['LIVERY'] = wrap
ref['PLATE_STOCK'] = next((m for m in donor_mats if tex_of(m, 'DiffuseTextureSampler') == '10_C3_82_CD'), None)
ref['TYRE_STOCK'] = next(m for m in donor_mats if m.name == '9A_C1_2B_51')
emp = collections.defaultdict(list)
for e in wcol.objects:
    if e.type == 'EMPTY': emp[e['placement']].append(e)
rim_e = next(e for e in emp['frontright'] if e['spinnable'] and not any(s.material.name == '9A_C1_2B_51' or 'Brakedisc' in str(s.material.get('shader_type', '')) for c in e.children for s in c.material_slots if s.material))
ref['WHEEL_STOCK'] = next(s.material for c in rim_e.children for s in c.material_slots if s.material and s.material.get('shader_type') == 'Vehicle_Wheel_Opaque')
log('reference materials:', {k: (v.name, v.get('shader_type')) for k, v in ref.items() if v is not None})
for im in bpy.data.images:
    p = os.path.join(LIB, im.name.split('.')[0] + '.dds')
    if im.get('is_shared_asset') and os.path.exists(p): im.filepath = p
SPEC_AO = ref['RIM'].node_tree.nodes['SpecularAndAOTextureSampler'].image
LIB_BLACK = bpy.data.images.get('89_20_8C_6D')
assert SPEC_AO is not None and LIB_BLACK is not None

# ------------------------------------------------------------------ axles + placement (real size)
AX = {}
tw_obj = by_mat('tyre.001'); tyre_ws = [tw_obj.matrix_world @ v.co for v in tw_obj.data.vertices]
for axle, sgn in (('front', -1), ('rear', 1)):
    s = [v for v in tyre_ws if v.x < 0 and v.y * sgn > 0]
    mn = Vector(map(min, *[tuple(v) for v in s])); mx = Vector(map(max, *[tuple(v) for v in s])); c = (mn + mx) / 2
    AX[axle] = dict(c=c, R=(mx.z - mn.z) / 2, w=mx.x - mn.x)
    log('source %s axle: centre %s R %.4f width %.4f' % (axle, [round(x, 4) for x in c], AX[axle]['R'], AX[axle]['w']))
d_f = emp['frontright'][0].matrix_world.translation.copy(); d_r = emp['rearright'][0].matrix_world.translation.copy()
def donor_tyre_r(pl):
    for e in emp[pl]:
        for c in e.children:
            if c.get('renderable_index') == 0 and any(sl.material and sl.material.name == '9A_C1_2B_51' for sl in c.material_slots):
                return max(math.hypot(v.co.y, v.co.z) for v in c.data.vertices)
ground = ((d_f.z - donor_tyre_r('frontright')) + (d_r.z - donor_tyre_r('rearright'))) / 2
src_ground = ((AX['front']['c'].z - AX['front']['R']) + (AX['rear']['c'].z - AX['rear']['R'])) / 2
off = Vector((0.0, (d_f.y + d_r.y) / 2 - (AX['front']['c'].y + AX['rear']['c'].y) / 2, ground - src_ground))
M = Matrix.Translation(off)
log('offset %s | wheelbase %.4f (donor %.4f) | donor ground %.4f' % (tuple(round(x, 4) for x in off), AX['rear']['c'].y - AX['front']['c'].y, d_r.y - d_f.y, ground))

# ------------------------------------------------------------------ textures
def lin2srgb(c): return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
made_imgs = {}
def save_png(im, name):
    path = os.path.join(texdir, name + '.png')
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    if im.packed_file: im.unpack(method='REMOVE')
    im.filepath = path; return im
def solid(name, lin_rgb, alpha=1.0):
    if name in made_imgs: return made_imgs[name]
    im = bpy.data.images.new(name, 4, 4, alpha=True)
    im.pixels = [lin2srgb(lin_rgb[0]), lin2srgb(lin_rgb[1]), lin2srgb(lin_rgb[2]), alpha] * 16
    made_imgs[name] = save_png(im, name); return made_imgs[name]
def src_img(im, new_name, lift=None, blur_axis=None):
    if new_name in made_imgs: return made_imgs[new_name]
    w, h = im.size
    assert w >= 4 and h >= 4 and not (w & (w - 1)) and not (h & (h - 1)), 'not power of two: %s' % im.name
    im2 = im.copy(); im2.name = new_name
    if lift is not None or blur_axis is not None:
        px = np.array(im.pixels[:]).reshape(h, w, 4)
        if lift is not None:      # hue-preserving lift of the peak channel: v -> v^lift
            m = px[..., :3].max(axis=2); g = np.where(m > 1e-4, np.power(np.maximum(m, 1e-4), lift) / np.maximum(m, 1e-4), 1.0)
            px[..., :3] = np.minimum(1.0, px[..., :3] * g[..., None])
        if blur_axis is not None:  # wrap-around box blur along one axis (1/10 of the texture)
            ax = 1 if blur_axis == 'u' else 0; n_ = px.shape[ax]; rad = max(4, n_ // 20); acc = np.zeros_like(px)
            for k in range(-rad, rad + 1): acc += np.roll(px, k, axis=ax)
            px = acc / (2 * rad + 1); px[..., 3] = 1.0
        im2.pixels = px.ravel().tolist()
    made_imgs[new_name] = save_png(im2, new_name); return made_imgs[new_name]
def tagof(im): return im.name.split('_baseColor')[0].replace('.', '_')
def tex(mn, suffix='', **kw):
    im = base_image(bpy.data.materials[mn]); return src_img(im, PFX + tagof(im) + suffix, **kw)
def plate_gradient(name):
    im = bpy.data.images.new(name, 16, 16, alpha=True); px = []
    for y in range(16): px += [0.0, 0.11 + 0.18 * y / 15.0, 0.0, 1.0] * 16
    im.pixels = px; made_imgs[name] = save_png(im, name); return im

# ------------------------------------------------------------------ islands (world space)
def islands(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table()
    seen = set(); out = []
    for f0 in bm.faces:
        if f0.index in seen: continue
        st = [f0]; seen.add(f0.index); fs = []
        while st:
            f = st.pop(); fs.append(f.index)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: seen.add(g.index); st.append(g)
        vs = [v.co.copy() for i in fs for v in bm.faces[i].verts]
        lo = Vector(map(min, *[tuple(v) for v in vs])); hi = Vector(map(max, *[tuple(v) for v in vs]))
        out.append((fs, lo, hi, (lo + hi) / 2))
    bm.free(); return out
FACE_ROLE = {}; rc = collections.Counter()
def tag(mn, fn):
    o = by_mat(mn)
    for fs, lo, hi, c in islands(o):
        r = fn(c, hi - lo, len(fs)); rc[(mn, r)] += len(fs)
        for f in fs: FACE_ROLE[(o.name, f)] = r
tag('window.001', lambda c, e, n: 'ws' if (e.x > 1.0 and c.y < -0.2) else 'headglass')          # windscreen; bumper lamp covers
tag('glass.001', lambda c, e, n: 'headglass' if c.y < -1.5 else 'win')                          # bumper/fog lamp glass; side windows
def rear_ind(c, e, n):
    ax = abs(c.x)
    if ax > 0.70: return 'amber'                                  # outer amber indicators
    if abs(ax - 0.422) < 0.03 and e.x > 0.05: return 'reverse'    # the light squares in the bar (white in the model's render)
    return 'tail'                                                 # red centre bar + inner red segments
tag('indicators.001', rear_ind)
log('face roles:', {'%s/%s' % k: v for k, v in sorted(rc.items())})
STEER = collections.defaultdict(set)
for o in body_src:
    for fs, lo, hi, c in islands(o):
        if all(STEER_BOX[k][0] < lo[k] and hi[k] < STEER_BOX[k][1] for k in range(3)): STEER[o].update(fs)
log('steering wheel faces %d in %d objects %s' % (sum(map(len, STEER.values())), len(STEER), sorted({mname(o) for o in STEER})))

# ------------------------------------------------------------------ HPR materials
made = {}
def hpr_mat(key, refkey, tex_=None, props=None, clear_normal=False):
    if key in made: return made[key]
    m = ref[refkey].copy(); m.name = PFX + key
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and (not n.image.get('is_shared_asset') or (clear_normal and n.name == 'NormalTextureSampler')):
            n.image = None
    for nm, im in (tex_ or {}).items():
        n = m.node_tree.nodes.get(nm); assert n is not None, (key, nm, [x.name for x in m.node_tree.nodes]); n.image = im
    for k, v in (props or {}).items(): m[k] = v
    if m.get('shader_type') == 'Vehicle_Wheel_Opaque':
        n = m.node_tree.nodes.get('SpecularAndAOTextureSampler')
        if n is not None and n.image is None: n.image = SPEC_AO
    made[key] = m; return m
def D(im): return {'DiffuseTextureSampler': im}
MATTE = {'mReflectionControls': [0.02] + list(ref['TRIM_BLACK']['mReflectionControls'])[1:]}
def lamp(key, srcmat, lit, lm, mult=None, props=None):
    diff = tex(srcmat, '_lit_bright' if lit else '', lift=0.1 if lit else None)
    pr = dict(props or {})
    if mult: pr['mSelfIlluminationMultiplier'] = [mult, 0.0, 0.0, 0.0]
    return hpr_mat(key, 'LAMP', {'DiffuseTextureSampler': diff, 'LightmapLightsTextureSampler': lm}, pr, clear_normal=True)
REAR_CH = {'LightmappedLightsRedChannelColour': [1.0, 0.021, 0.003, 1.0], 'LightmappedLightsGreenChannelColour': [0.35, 0.007, 0.001, 1.0],
           'LightmappedLightsBlueChannelColour': [1.0, 1.0, 1.0, 1.0]}
STAT = collections.Counter()
def choose(o, mn, fi):
    STAT[mn] += 1; role = FACE_ROLE.get((o.name, fi))
    WS = lambda: hpr_mat('Windscreen', 'WINDSCREEN', props={'mGlassControls': [0.04, 0.15, 2.5, 0.25]})
    WIN = lambda: hpr_mat('Windows', 'GLASS_WINDOWS', props={'mGlassControls': [0.05, 0.5, 15.0, 0.55]})
    HG = lambda: hpr_mat('HeadlightGlass', 'GLASS_LAMP_CLEAR')
    if mn == 'window.001': return WS() if role == 'ws' else HG()
    if mn == 'glass.001': return HG() if role == 'headglass' else WIN()
    if mn in ('black_glass.001', 'PGT1CPITGLASS.001'): return WIN()
    if mn == 'wccarbody.001': return HG()                                       # headlamp lenses
    HEAD = {'LightmappedLightsGreenChannelColour': [1.0, 0.95, 0.85, 1.0]}
    if mn in ('Bulbs.001', 'lightsssssss.001', 'head_light.001'):              # headlamp reflectors/bulbs + low bumper lamps
        return lamp('Headlights_' + mn.split('.')[0], mn, True, solid(PFX + 'lightmap_head_G', (0, 1, 0)), 5.0, HEAD)
    if mn in ('frontindicator.001', 'intermitente_911GT1.001', 'rearlamps.001'):  # indicators, lamp bodies: unlit
        return lamp('Unlit_' + mn.split('.')[0], mn, False, LIB_BLACK)
    if mn == 'brakes.001': return lamp('BrakeLamps', mn, True, solid(PFX + 'lightmap_tail_RG', (1, 1, 0)), 5.0, REAR_CH)
    if mn == 'indicators.001':
        if role == 'amber': return lamp('RearIndicators', mn, False, LIB_BLACK)
        if role == 'reverse': return lamp('Reverse', mn, True, solid(PFX + 'lightmap_reverse_B', (0, 0, 1)), 8.0, REAR_CH)
        return lamp('Taillights', mn, True, solid(PFX + 'lightmap_tail_RG', (1, 1, 0)), 5.0, REAR_CH)
    if mn == 'Carbody_paint.001':     # split over two identical materials (65535-vertex limit per material)
        return hpr_mat('Livery' if (o.matrix_world @ o.data.polygons[fi].center).x < 0 else 'LiveryB', 'LIVERY', D(tex(mn)))
    if mn == 'mirror.001': return hpr_mat('Mirror', 'MIRROR')
    mat = bpy.data.materials[mn]; im = base_image(mat)
    if im is None: return hpr_mat('Solid_' + mn.split('.')[0], 'INTERIOR_TEX', D(solid(PFX + 'solid_' + mn.split('.')[0], bsdf_colour(mat))))
    if alpha_linked(mat): return hpr_mat('Alpha_' + tagof(im), 'GRILLE', D(src_img(im, PFX + tagof(im) + '_alpha')))
    return hpr_mat('Tex_' + tagof(im), 'INTERIOR_TEX', D(src_img(im, PFX + tagof(im))))

# ------------------------------------------------------------------ mesh helpers
tmp = bpy.data.collections.new(PFX + 'TMP'); bpy.context.scene.collection.children.link(tmp)
UVFIX = collections.Counter()
def world_copy(o, mat_fn, keep=None, name=None, extra=None):
    me = o.data.copy(); mn = mname(o); smat = bpy.data.materials[mn]
    keys = []; drop = []
    for p in me.polygons:
        k = keep(o, p) if keep else True
        drop.append(not k); keys.append(mat_fn(o, mn, p.index) if k else None)
    uniq = [m for m in dict.fromkeys(keys) if m is not None]
    for i in range(len(me.materials)): pass
    while len(me.materials) < len(uniq): me.materials.append(None)
    for i, m in enumerate(uniq): me.materials[i] = m
    idx = {m: i for i, m in enumerate(uniq)}
    for p, k in zip(me.polygons, keys): p.material_index = idx.get(k, 0)
    T = (extra or Matrix.Identity(4)) @ M @ o.matrix_world; me.transform(T)
    if T.determinant() < 0: me.flip_normals()
    want = uv_layer_for(smat) or me.uv_layers[0].name
    src_uv = [d.uv.copy() for d in me.uv_layers[want].data]
    for nm in [u.name for u in me.uv_layers]: me.uv_layers.remove(me.uv_layers[nm])
    uvl = me.uv_layers.new(name='UVMap'); mp = uv_mapping(smat)
    for i, uv in enumerate(src_uv):
        if mp: uv = Vector((uv.x * mp[1].x + mp[0].x, uv.y * mp[1].y + mp[0].y))
        uvl.data[i].uv = uv
    for p in me.polygons:
        us = [uvl.data[li].uv for li in p.loop_indices]; du, dv = math.floor(min(u.x for u in us)), math.floor(min(u.y for u in us))
        if du or dv:
            UVFIX[mn] += 1
            for li in p.loop_indices: uvl.data[li].uv = (uvl.data[li].uv.x - du, uvl.data[li].uv.y - dv)
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i, d in enumerate(drop) if d], context='FACES')
    bm.to_mesh(me); bm.free()
    while len(me.materials) > len(uniq): me.materials.pop()
    ob = bpy.data.objects.new((name or o.name)[:50], me); tmp.objects.link(ob); return ob
def join(objs, name):
    objs = [o for o in objs if len(o.data.polygons)]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
    ob = objs[0]; ob.name = name; ob.data.name = name; return ob
def finish_mesh(ob):
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for nm in ('UV2Map', 'UV3Map'):
        if nm not in me.uv_layers:
            u = me.uv_layers.new(name=nm)
            for a, b in zip(me.uv_layers['UVMap'].data, u.data): b.uv = a.uv
    if 'VColor1' not in me.color_attributes:
        vc = me.color_attributes.new('VColor1', 'BYTE_COLOR', 'CORNER')
        for d in vc.data: d.color = (1, 1, 1, 1)
    per = collections.defaultdict(set)
    for p in me.polygons: per[p.material_index].update(p.vertices)
    return len(me.polygons), max((len(v) for v in per.values()), default=0)
def set_bounds(ob):
    vs = [v.co for v in ob.data.vertices]
    mn_ = Vector(map(min, *[tuple(v) for v in vs])); mx_ = Vector(map(max, *[tuple(v) for v in vs]))
    ob['object_center'] = list((mn_ + mx_) / 2); ob['object_radius'] = (mx_ - mn_).length / 2
def place_under(ob, parent, local_matrix):
    ob.data.transform(local_matrix)
    if local_matrix.determinant() < 0: ob.data.flip_normals()
    for c in list(ob.users_collection): c.objects.unlink(ob)
    for c in parent.users_collection: c.objects.link(ob)
    ob.parent = parent; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = Matrix.Identity(4)
    ob['renderable_index'] = 0; ob['is_shared_asset'] = False; ob['flags0'] = 0; ob['flags1'] = -1
    set_bounds(ob)
def one_renderable(e):
    old = list(e['renderable_indices']); e['renderable_indices'] = [255 if x == 255 else 0 for x in old]
    return old, list(e['renderable_indices'])
def double_side(o, tag_):
    m = o.data; m.calc_normals_split(); n0 = len(m.polygons); fvn = []
    for p in m.polygons:
        d = {}
        for li in p.loop_indices:
            nv = m.loops[li].normal.copy()
            if nv.dot(p.normal) < 0: nv = -nv
            d[m.loops[li].vertex_index] = nv
        fvn.append(d)
    bm = bmesh.new(); bm.from_mesh(m); bm.faces.ensure_lookup_table()
    res = bmesh.ops.duplicate(bm, geom=list(bm.faces)); nf = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
    fmap = res['face_map']; pairs = [(f.index, fmap[f]) for f in list(bm.faces)[:n0]]
    bmesh.ops.reverse_faces(bm, faces=nf); bm.verts.index_update(); bm.faces.index_update()
    src_of = {x.index: fi for fi, x in pairs}; d2o = {}
    for a_, b_ in res['vert_map'].items():
        if a_.index < len(m.vertices): d2o[b_.index] = a_.index
        else: d2o[a_.index] = b_.index
    bm.to_mesh(m); bm.free(); m.update(); new = []
    for p in m.polygons:
        for li in p.loop_indices:
            vi = m.loops[li].vertex_index
            new.append(tuple(fvn[p.index][vi]) if p.index < n0 else tuple(-fvn[src_of[p.index]][d2o[vi]]))
    m.use_auto_smooth = True; m.normals_split_custom_set(new); m.update(); set_bounds(o)
    log('%s %s: %d -> %d faces (double-sided)' % (tag_, o.name, n0, len(m.polygons)))

# ------------------------------------------------------------------ part 0 (body + plate), part 1 (steering wheel)
parts = sorted([e for e in gcol.objects if e.type == 'EMPTY'], key=lambda e: e['object_index'])
assert len(parts) == 2
for e in parts:
    for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
body_obj = join([world_copy(o, choose, keep=lambda o, p: p.index not in STEER[o]) for o in body_src], PFX + 'Body')
place_under(body_obj, parts[0], parts[0].matrix_world.inverted())
log('source faces per material:', dict(STAT)); log('faces shifted by whole UV tiles:', dict(UVFIX))
steer_obj = join([world_copy(o, choose, keep=lambda o, p: p.index in STEER[o]) for o in STEER], PFX + 'SteeringWheel')
vg = steer_obj.vertex_groups.new(name=STEER_BONE); vg.add(list(range(len(steer_obj.data.vertices))), 1.0, 'REPLACE')
sv = [v.co.copy() for v in steer_obj.data.vertices]
STEER_C = Vector([(min(v[i] for v in sv) + max(v[i] for v in sv)) / 2 for i in range(3)])
place_under(steer_obj, parts[1], parts[1].matrix_world.inverted())
# no plate: race car without a plate recess (default while the user is away; ask)
pm = None

# ------------------------------------------------------------------ wheels (right side; left = mirrored right Models in game)
def role(e):
    if not e['spinnable']: return 'Caliper'
    mats = [sl.material for c in e.children for sl in c.material_slots if sl.material]
    if any(m.name == '9A_C1_2B_51' for m in mats): return 'Tyre'
    if any('Brakedisc' in str(m.get('shader_type', '')) for m in mats): return 'BrakeDisc'
    return 'Rim'
def tyre_mat(mn):
    key = 'Tyre_' + mn.split('.')[0]
    if key in made: return made[key]
    m = ref['TYRE_STOCK'].copy(); m.name = PFX + key
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and not n.image.get('is_shared_asset'): n.image = None
    m.node_tree.nodes['DiffuseTextureSampler'].image = tex(mn)
    m.node_tree.nodes['BlurDiffuseTextureSampler'].image = tex(mn, '_blur', blur_axis=CIRC.get(mn, 'u'))
    made[key] = m; return m
def wheel_mat(o, mn, fi):
    if mn == 'tyre.001': return tyre_mat(mn)
    if mn in ('rim.001', 'inner_rim.001', 'outer_rim.001'): return hpr_mat('Rim', 'RIM', D(tex(mn)))         # shared rim atlas (blur_lip texture)
    if mn == 'wheel_black.001': return hpr_mat('RimCap', 'WHEEL_STOCK', D(tex(mn)))
    if mn == 'rotor.001': return hpr_mat('BrakeDisc', 'WHEEL_STOCK', D(tex(mn, '_disc_dark', lift=3.0)))       # darkened (TVR: discs too bright)
    if mn == 'caliper.001': return hpr_mat('Caliper', 'WHEEL_STOCK', D(tex(mn)))
    if mn == 'badge.001': return hpr_mat('CaliperBadge', 'WHEEL_STOCK', D(tex(mn)))                       # caliper logo rides with the caliper
    raise RuntimeError(mn)
# circumferential UV axis per tyre material (edges running purely around the wheel)
CIRC = {}
for mn in ('tyre.001',):
    o = by_mat(mn); me = o.data; mw = o.matrix_world; uv = me.uv_layers[0].data; c = AX['front']['c']; su = sv_ = 0.0
    for p in me.polygons:
        if (mw @ p.center).x > 0 or (mw @ p.center).y > 0: continue
        lis = list(p.loop_indices)
        for a_, b_ in zip(lis, lis[1:] + lis[:1]):
            pa, pb = mw @ me.vertices[me.loops[a_].vertex_index].co - c, mw @ me.vertices[me.loops[b_].vertex_index].co - c
            da = abs(math.atan2(pb.z, pb.y) - math.atan2(pa.z, pa.y)); da = min(da, 2 * math.pi - da)
            if da > 1e-3 and abs(math.hypot(pb.y, pb.z) - math.hypot(pa.y, pa.z)) + abs(pb.x - pa.x) < 1e-3:
                su += abs(uv[b_].uv.x - uv[a_].uv.x); sv_ += abs(uv[b_].uv.y - uv[a_].uv.y)
    CIRC[mn] = 'u' if su >= sv_ else 'v'
log('tyre circumferential UV axis:', CIRC)
SRCS = {'Tyre': ['tyre.001'], 'Rim': ['rim.001', 'inner_rim.001', 'outer_rim.001', 'wheel_black.001'], 'BrakeDisc': ['rotor.001'], 'Caliper': ['caliper.001', 'badge.001']}
bverts = [body_obj.matrix_world @ v.co for v in body_obj.data.vertices]
TWOSIDE = []; NORMAL_SHIFT = {}; RIMS = {}
for axle in ('front', 'rear'):
    A = AX[axle]; c_d = M @ A['c']
    arch = [-v.x for v in bverts if abs(v.y - c_d.y) < 0.30 and c_d.z + 0.55 * A['R'] < v.z < c_d.z + A['R'] + 0.12 and v.x < 0]
    outer_now = -(c_d.x - A['w'] / 2); shift = 0.0
    if arch:
        lip = max(arch); shift = max(-0.03, min(0.03, outer_now - (lip - 0.015)))
        log('%s axle: tyre outer %.3f, arch lip %.3f -> track moved %+.1f mm inward (capped 30 mm)' % (axle, outer_now, lip, shift * 1000))
    c_new = Vector((c_d.x + shift, c_d.y, c_d.z))
    right, left = emp[axle + 'right'], emp[axle + 'left']
    for e in right: e.location = tuple(c_new)
    for e in left: e.location = (-c_new.x, c_new.y, c_new.z)
    bpy.context.view_layer.update()
    log('%s axle: wheel centre %s (donor %s)' % (axle, [round(x, 4) for x in c_new], [round(x, 4) for x in (d_f if axle == 'front' else d_r)]))
    for e in sorted(right, key=lambda e: {'Rim': 0, 'BrakeDisc': 1, 'Caliper': 2, 'Tyre': 3}[role(e)]):
        r = role(e); rot = e.matrix_world.to_3x3().to_4x4()
        for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
        src_axle = axle                                            # the 959 has separate front/rear disc Models
        sgn = -1 if src_axle == 'front' else 1
        Ac = AX[src_axle]['c']
        keep = lambda o, p, sgn=sgn: (o.matrix_world @ p.center).x < 0 and (o.matrix_world @ p.center).y * sgn > 0
        pieces = [world_copy(by_mat(mn), wheel_mat, keep=keep, name='%s%s_%s' % (PFX, r, axle)) for mn in SRCS[r]]
        ob = join(pieces, '%s%s_%s' % (PFX, r, axle))
        place_under(ob, e, rot.inverted() @ Matrix.Translation(-(M @ Ac)))
        f, worst = finish_mesh(ob)
        NORMAL_SHIFT[ob.name] = c_new - c_d if src_axle == axle else (c_new - c_d) + ((M @ AX[axle]['c']) - (M @ Ac)) * 0
        if r in ('Caliper', 'BrakeDisc'): TWOSIDE.append(ob)
        if r == 'Rim': RIMS[axle] = ob
        log('%s %s: %d triangles, materials %s%s' % (r, axle, f, [m.name for m in ob.data.materials], ' (front rotor, shared Model)' if r == 'BrakeDisc' and axle == 'rear' else ''))
        log('wheel empty %s %s %s: slots %s -> %s' % (e.name, axle, r, *one_renderable(e)))
    for e in left:
        twin = next(x for x in right if x['object_index'] == e['object_index'] - 4)
        srcob = twin.children[0]
        for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
        ob = bpy.data.objects.new(srcob.name + '_L', srcob.data)
        for c in e.users_collection: c.objects.link(ob)
        ob.parent = e; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = Matrix.Identity(4)
        for k in ('renderable_index', 'is_shared_asset', 'flags0', 'flags1', 'object_center', 'object_radius'): ob[k] = srcob[k]
        one_renderable(e)
# calipers >= 20 mm behind the rim (F1 GTR lesson: wheel positions are low precision in game)
for axle in ('front', 'rear'):
    cal = next(c for e in emp[axle + 'right'] if not e['spinnable'] for c in e.children); rim = RIMS[axle]
    cr = [math.hypot(v.co.y, v.co.z) for v in cal.data.vertices]; r0, r1 = min(cr), max(cr)
    rim_i = [i for i, m in enumerate(rim.data.materials) if m.name == PFX + 'Rim']      # spokes only (not the hub disc)
    rv = {v for p in rim.data.polygons if p.material_index in rim_i for v in p.vertices}
    band = [rim.data.vertices[i].co.x for i in rv if r0 <= math.hypot(rim.data.vertices[i].co.y, rim.data.vertices[i].co.z) <= r1]
    spoke_in = min(band) if band else 9; cmax = max(v.co.x for v in cal.data.vertices)
    sh = min(0.0, (spoke_in - 0.020) - cmax)
    if sh: cal.data.transform(Matrix.Translation((sh, 0, 0))); NORMAL_SHIFT[cal.name] = NORMAL_SHIFT[cal.name] + cal.parent.matrix_world.to_3x3() @ Vector((sh, 0, 0))
    log('%s caliper: outer x %.3f, rim inner face in band %.3f -> moved %+.1f mm' % (axle, cmax, spoke_in, sh * 1000))

# ------------------------------------------------------------------ finish parts
for e, ob in ((parts[0], body_obj), (parts[1], steer_obj)):
    f, worst = finish_mesh(ob); set_bounds(ob)
    old, new = one_renderable(e)
    log('%s: %d triangles, %d materials, max unique verts in one material %d (limit 65535) | part %d slots %s -> %s, lod %s' % (
        ob.name, f, len(ob.data.materials), worst, e['object_index'], old, new, list(e['lod_distances'])))
bpy.context.view_layer.update()
def fix_normals(o, shift):
    me = o.data; me.calc_normals_split(); mw = o.matrix_world; it = mw.inverted().transposed().to_3x3(); back = mw.to_3x3().transposed()
    new = []; dev = []; miss = 0
    for p in me.polygons:
        fn = (it @ p.normal).normalized()
        for li in p.loop_indices:
            l = me.loops[li]; q = mw @ me.vertices[l.vertex_index].co - off - shift
            best = None; bd = -2
            for co, i, dist in SRC_KD.find_range(q, 2e-4):
                s = fn.dot(SRC_F[i])
                if s > bd: bd, best = s, i
            if best is None or bd < 0.5: miss += 1; new.append(tuple(l.normal)); continue
            cur = (it @ l.normal).normalized(); dev.append(math.degrees(cur.angle(SRC_N[best], 0)))
            new.append(tuple((back @ SRC_N[best]).normalized()))
    me.use_auto_smooth = True; me.normals_split_custom_set(new); me.update()
    dev.sort()
    log('normals %-22s loops %6d matched %6d miss %5d' % (o.name, len(new), len(dev), miss))
fix_normals(body_obj, Vector()); fix_normals(steer_obj, Vector())
for o in list(bpy.data.objects):
    if o.name in NORMAL_SHIFT:
        fix_normals(o, NORMAL_SHIFT[o.name])
for o in TWOSIDE: double_side(o, 'wheel part')
# body faces inside the wheel volumes (F1 GTR lesson: wheel decals must ride with the wheel) -> report only
inside = collections.Counter()
for axle in ('front', 'rear'):
    t = next(c for e in emp[axle + 'right'] for c in e.children if c.data.materials[0].get('shader_type') == 'Vehicle_Tyre')
    tinv = t.matrix_world.inverted(); R = max(math.hypot(v.co.y, v.co.z) for v in t.data.vertices); xs = [v.co.x for v in t.data.vertices]
    for p in body_obj.data.polygons:
        l = tinv @ (body_obj.matrix_world @ p.center)
        if math.hypot(l.y, l.z) < R - 0.01 and min(xs) < l.x < max(xs): inside[(axle, body_obj.data.materials[p.material_index].name)] += 1
log('body faces inside the right wheel volumes (check for decals):', dict(inside))

# ------------------------------------------------------------------ steering bone to the wheel centre
arm = next(o for o in skcol.objects if o.type == 'ARMATURE')
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones[STEER_BONE]; old = eb.head.copy()
d = arm.matrix_world.inverted() @ STEER_C - eb.head; eb.head += d; eb.tail += d
bpy.ops.object.mode_set(mode='OBJECT')
log('%s moved from %s to %s (armature space), wheel centre world %s' % (STEER_BONE, [round(x, 3) for x in old],
    [round(x, 3) for x in arm.data.bones[STEER_BONE].head_local], [round(x, 3) for x in STEER_C]))

# ------------------------------------------------------------------ preview nodes
CHN = {'R': 'LightmappedLightsRedChannelColour', 'G': 'LightmappedLightsGreenChannelColour', 'B': 'LightmappedLightsBlueChannelColour'}
for m in list(made.values()) + ([pm] if pm else []):
    nt = m.node_tree; sep = next((n for n in nt.nodes if n.type in ('SEPRGB', 'SEPARATE_COLOR')), None)
    if sep:
        for out in sep.outputs:
            key = {'R': 'R', 'G': 'G', 'B': 'B', 'Red': 'R', 'Green': 'G', 'Blue': 'B'}.get(out.name)
            if key is None or CHN[key] not in m: continue
            for l in out.links:
                mix = l.to_node
                if mix.type != 'MIX_RGB': continue
                a, b = mix.inputs['Color1'], mix.inputs['Color2']
                tgt = b if sum(b.default_value[:3]) >= sum(a.default_value[:3]) else a
                tgt.default_value = list(m[CHN[key]])[:4]
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is not None and m.get('shader_type') == 'Vehicle_Opaque_Textured_NormalMapped_Emissive_AO' and bsdf.inputs['Emission'].is_linked:
        glow = bsdf.inputs['Emission'].links[0].from_node; diff = nt.nodes['DiffuseTextureSampler']
        mul = nt.nodes.new('ShaderNodeMixRGB'); mul.name = 'GlowTimesDiffuse'; mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
        nt.links.new(glow.outputs['Color'], mul.inputs['Color1']); nt.links.new(diff.outputs['Color'], mul.inputs['Color2']); nt.links.new(mul.outputs['Color'], bsdf.inputs['Emission'])
        bsdf.inputs['Emission Strength'].default_value = float(m['mSelfIlluminationMultiplier'][0])
    if 'Glass' in str(m.get('shader_type', '')) and 'mGlassControls' in m and bsdf is not None:
        bsdf.inputs['Alpha'].default_value = 1.0 - m['mGlassControls'][3]
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.name == 'NormalTextureSampler' and n.image is None:
            for l in list(n.outputs[0].links): nt.links.remove(l)

# ------------------------------------------------------------------ clean up
keep = set(o for c in [veh] + list(veh.children_recursive) for o in c.objects)
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if c != veh and c not in veh.children_recursive: bpy.data.collections.remove(c)
for _ in range(3): bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
isglass = lambda m: 'Glass' in str(m.get('shader_type', ''))
me = body_obj.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
kd = kdtree.KDTree(len(bm.faces))
for f in bm.faces: kd.insert(f.calc_center_median(), f.index)
kd.balance(); dead = set(); dstats = collections.Counter()
for f in bm.faces:
    if f.index in dead: continue
    for co, j, dd in kd.find_range(f.calc_center_median(), 0.0006):
        if j == f.index or j in dead: continue
        g = bm.faces[j]
        if f.normal.dot(g.normal) < 0.98 or abs(f.calc_area() - g.calc_area()) > 0.3 * max(f.calc_area(), g.calc_area()): continue
        mf, mg = me.materials[f.material_index], me.materials[g.material_index]
        kill = g if mf == mg else (f if isglass(mf) and not isglass(mg) else (g if isglass(mg) and not isglass(mf) else None))
        if kill is None: continue
        dead.add(kill.index); dstats[me.materials[kill.material_index].name] += 1
        if kill == f: break
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(dead)], context='FACES'); bm.to_mesh(me); bm.free()
set_bounds(body_obj); log('coplanar duplicate faces removed: %s' % dict(dstats))
used = {m for o in bpy.data.objects if o.type == 'MESH' for m in o.data.materials if m}
for m in list(bpy.data.materials):
    if m not in used: bpy.data.materials.remove(m)
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
for im in list(bpy.data.images):
    if '.' not in im.name: continue
    base, suf = im.name.rsplit('.', 1)
    if not suf.isdigit(): continue
    b = bpy.data.images.get(base)
    if b is not None and b != im: im.user_remap(b); bpy.data.images.remove(im)
    elif b is None: im.name = base
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    if not m.name.startswith(PFX): continue
    tx = ['%s=%s(%dx%d)%s' % (n.name.replace('TextureSampler', ''), n.image.name, n.image.size[0], n.image.size[1], '[lib]' if n.image.get('is_shared_asset') else '')
          for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    log('MAT', m.name, m.get('shader_type'), tx)
bpy.ops.wm.save_as_mainfile(filepath=out_path)
open(os.path.splitext(out_path)[0] + '_build_log.txt', 'w').write('\n'.join(LOG))
log('SAVED', out_path)
