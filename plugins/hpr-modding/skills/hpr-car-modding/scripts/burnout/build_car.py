"""Burnout Paradise Remastered car -> HPR slot (batch_cars.py runs it).
blender -b <vanilla_donor.blend> --python build_car.py -- <bpr_fresh_import.blend> <slot> <racer|cop> <out.blend> <texdir> <PFX>

Rules (all verified against the vanilla GT500 / GT500 Police and the HPR shader disassembly):
* geometry, UVs and textures come from Burnout LOD0; every material is a copy of a vanilla GT500/Police material
  (params + sampler states), with GT500-only baked maps (AO, body lightmap, emissive) removed so the exporter
  uses HPR's defaults.
* Burnout UVs sit at v in [-1, 0]; they are moved to [0, 1] and written to UVMap/UV2Map/UV3Map identically
  (UV3 is a clamped format in HPR - that clamp is what broke the old cop livery and racer stripes).
* no Wrap shaders (they draw HPR wraps through the second UV set).
* no resource IDs are generated and nothing is exported."""
import bpy, bmesh, math, os, sys, collections
from mathutils import Vector, Matrix
bpr_path, slot, mode, out_path, texdir, PFX = sys.argv[sys.argv.index('--') + 1:]
os.makedirs(texdir, exist_ok=True)
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print('BUILD', s)

veh = bpy.data.collections['VEH_%s_MS' % slot]
def coll(suffix): return next(c for c in veh.children_recursive if c.name == slot + suffix)
gcol, wcol = coll('_Graphics'), coll('_Wheels')
donor_mats = {m.name for m in bpy.data.materials}

# ---------------------------------------------------------------- vanilla reference materials (by exact vanilla name)
CFG = {   # per slot: paint shader style and where Burnout's plate sits in the body texture (u0, u1, v0, v1)
    '118454': dict(paint='two', plate=(0.869, 1.0, 0.927, 1.0)),
    '345203': dict(paint='livery', plate=None),
    '293124': dict(paint='livery', plate=(0.84, 0.915, 0.72, 0.85), brakes=True),   # open 10-spoke wheels: brakes visible
    '383641': dict(paint='livery', plate=None, brakes=True),   # Hunter Citizen over SCPD Charger SRT8; Burnout plate is a decal
    '1111632': dict(paint='livery', plate=None, brakes=True, siren_z=0.85, sirens='blue'),   # Rossolini PCPD LM Classic over 911 Turbo (930) Police: low car, all-blue bar (user's choice)
}.get(slot)
import json
_J = json.load(open(os.environ['CAR_CFG'])) if os.environ.get('CAR_CFG') else None   # batch_cars.py writes cfg + refn per car
if _J: CFG = _J['cfg']
SIREN_Z = CFG.get('siren_z', 1.3)
REFN = {
    # 930 Police has no 1Bit decal / 1Bit rim: those two come from the vanilla Charger (appended into donor_1111632_mix.blend)
    '1111632': dict(PAINT='61_8E_5F_E8', HEAD='BC_4B_F7_E9', TAIL='CA_51_AF_AB', WINDOW='A2_67_5A_E5',
                    MIRROR='81_CE_AB_9C', CHROME='9E_A1_A6_94', TEXTURED='10_A8_5C_30', PLASTIC='97_E9_44_C0', DECAL='C7_9D_B9_55',
                    INTERIOR='FE_57_0F_9E', TYRE='9A_C1_2B_51', RIM='EF_16_53_1A', RIMALPHA='79_A5_A5_61',
                    SIREN_A='8F_13_C0_D7', SIREN_B='8F_13_C0_D7'),
    '383641': dict(PAINT='2E_D0_F1_D0', HEAD='64_A8_6F_66', TAIL='A0_28_FA_A0', WINDOW='53_58_65_A1',
                   MIRROR='81_CE_AB_9C', CHROME='F9_E5_21_67', TEXTURED='9B_CE_17_45', PLASTIC='7A_48_CD_BB', DECAL='C7_9D_B9_55',
                   INTERIOR='4E_36_CD_EB', TYRE='9A_C1_2B_51', RIM='1B_A2_13_BA', RIMALPHA='79_A5_A5_61',
                   SIREN_A='8A_85_E7_B2', SIREN_B='35_01_D0_E0'),
    '293124': dict(PAINT='D2_7E_FA_5A', PLATE='61_60_D4_F2', HEAD='4C_4B_A5_B1', TAIL='A8_AB_75_17', WINDOW='93_AE_99_1F',
                   MIRROR='81_CE_AB_9C', CHROME='59_AA_B5_42', TEXTURED='08_BC_7D_44', PLASTIC='B0_B1_45_0D', DECAL='41_77_7F_4E',
                   INTERIOR='DE_48_7F_67', TYRE='9A_C1_2B_51', RIM='4D_5B_B2_28', RIMALPHA='8B_92_DD_27'),
}.get(slot) or {
    'racer': dict(PAINT='3D_27_E3_A8', PLATE='87_55_9F_88', HEAD='AA_35_89_F5', TAIL='1A_E7_3F_12', WINDOW='1F_71_7A_AD',
                  MIRROR='81_CE_AB_9C', CHROME='AE_AF_5C_BF', TEXTURED='3C_CF_97_6B', PLASTIC='84_16_45_1C', DECAL='BD_7C_1D_52',
                  INTERIOR='C2_B8_51_BB', TYRE='9A_C1_2B_51', RIM='43_C0_B2_32', RIMALPHA='48_72_D2_A3'),
    'cop':   dict(PAINT='BB_97_BF_89', HEAD='AA_35_89_F5', TAIL='1A_E7_3F_12', WINDOW='1F_71_7A_AD',
                  MIRROR='81_CE_AB_9C', CHROME='AE_AF_5C_BF', TEXTURED='3C_CF_97_6B', PLASTIC='7A_48_CD_BB', DECAL='BF_5C_7B_DD',
                  INTERIOR='C2_B8_51_BB', TYRE='9A_C1_2B_51', RIM='43_C0_B2_32', RIMALPHA='48_72_D2_A3',
                  SIREN_A='8A_85_E7_B2', SIREN_B='35_01_D0_E0'),
}[mode]
if _J: REFN = _J['refn']
REF = {k: bpy.data.materials[v] for k, v in REFN.items()}
SHADER_OVERRIDE = {'PAINT': 'Vehicle_Opaque_Two_PaintGloss_Textured_LightmappedLights_Livery' if CFG['paint'] == 'two' else 'Vehicle_Opaque_PaintGloss_Textured_LightmappedLights_Livery',
                   'WINDOW': 'Vehicle_Glass_Emissive_Coloured_Singlesided'}
for k, m in REF.items(): log('ref %-9s <- vanilla %s %s' % (k, m.name, m.get('shader_type')))

# vanilla shared textures that are generic (not tied to the GT500 UV layout) and may stay
KEEP_SHARED_OK = True
BAKED = ('AoMapTextureSampler', 'LightmapLightsTextureSampler', 'EmissiveTextureSampler')

# ---------------------------------------------------------------- Burnout source
with bpy.data.libraries.load(bpr_path) as (src, dst):
    dst.collections = list(src.collections)
bprc = [c for c in dst.collections if c]
for c in bprc:
    if not any(c.name in [x.name for x in p.children] for p in bprc): bpy.context.scene.collection.children.link(c)
bpr_g = next(c for c in bprc if c.get('resource_type') == 'GraphicsSpec' and c.name.endswith('_Graphics'))
bpr_w = next(c for c in bprc if c.get('resource_type') == 'WheelGraphicsSpec' and c.name.endswith('_Graphics'))
specs = {o['WheelSide']: o for c in bprc if c.get('resource_type') == 'WheelSpecs' for o in c.objects}
def lod0(e):
    k = [c for c in e.children if c.type == 'MESH']
    return min(k, key=lambda c: (c.get('renderable_index', 99), c.get('lod_distance', 1e9))) if k else None
parts = [m for e in bpr_g.objects if e.type == 'EMPTY' and not e.get('is_shattered_glass') for m in [lod0(e)] if m]
wheel_emp = next(e for e in bpr_w.objects if e.type == 'EMPTY' and not e.get('is_caliper'))
wheel_src = lod0(wheel_emp)
log('Burnout LOD0 parts', len(parts), 'faces', sum(len(o.data.polygons) for o in parts), '| wheel', wheel_src.name, len(wheel_src.data.polygons), 'faces')

ROT = Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))   # Burnout x-fwd/y-left -> HPR front -y
emp = collections.defaultdict(list)
for e in wcol.objects:
    if e.type == 'EMPTY': emp[e['placement']].append(e)
d_front = emp['frontright'][0].matrix_world.translation.copy(); d_rear = emp['rearright'][0].matrix_world.translation.copy()
c_front = ROT @ specs['FR'].matrix_world.translation; c_rear = ROT @ specs['RR'].matrix_world.translation
M = Matrix.Translation(Vector((0.0, (d_front.y + d_rear.y) / 2 - (c_front.y + c_rear.y) / 2, 0.0))) @ ROT
log('wheelbase Burnout %.3f vs donor %.3f' % (c_rear.y - c_front.y, d_rear.y - d_front.y))
REAR_Y = max((M @ o.matrix_world @ Vector(c)).y for o in parts for c in o.bound_box)

# ---------------------------------------------------------------- textures
def pot(n): return 1 << max(2, (n - 1).bit_length())
saved = {}
def save_img(name, w, h, px):
    if name in saved: return saved[name]
    im = bpy.data.images.new(name, w, h, alpha=True); im.pixels = px
    nw, nh = pot(w), pot(h)
    if (nw, nh) != (w, h): im.scale(nw, nh)
    im.filepath_raw = os.path.join(texdir, name + '.png'); im.file_format = 'PNG'; im.save(); im.filepath = im.filepath_raw
    saved[name] = im; return im
def tex(im, tag, fn=None):
    if im is None: return None
    key = '%s_%s' % (PFX, tag)
    if key in saved: return saved[key]
    px = list(im.pixels)
    if fn: px = fn(px)
    return save_img(key, im.size[0], im.size[1], px)
def node_img(m, nm):
    if not m or not m.node_tree: return None
    n = m.node_tree.nodes.get(nm)
    return n.image if n and n.image and n.image.size[0] else None
def mask_from_alpha(px):            # two-paint mask: alpha 1 = secondary colour (Burnout stripe), rgb white
    q = px[:]
    for i in range(0, len(q), 4): q[i] = q[i + 1] = q[i + 2] = 1.0
    return q
def stripe_mask(im):
    """rgb white, alpha = Burnout stripe alpha, with the plate corner cleared (trim faces sample it -> primary colour)"""
    w, h = im.size
    def f(px):
        q = mask_from_alpha(px)
        x0, y0 = int(PLATE_RECT[0] * w) - 4, int(PLATE_RECT[1] * h) - 4
        for y in range(max(0, y0), h):
            for x in range(max(0, x0), w): q[(y * w + x) * 4 + 3] = 0.0
        return q
    return f
def opaque(px):
    q = px[:]
    for i in range(3, len(q), 4): q[i] = 1.0
    return q
def lens_lightmap(chan):            # gentle glow for lenses without a Burnout emissive: brightness of the lens texture
    def f(px):
        q = [0.0] * len(px)
        for i in range(0, len(px), 4):
            l = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]
            for c, k in chan.items(): q[i + c] = min(1.0, l * k)
            q[i + 3] = 1.0
        return q
    return f

NO_GLOW = save_img(PFX + '_lightmap_off', 4, 4, [0.0, 0.0, 0.0, 1.0] * 16)   # explicit black lightmap: lamp never lights up

# ---------------------------------------------------------------- HPR materials
made = {}
def hpr(key, refkey, images=None, props=None):
    if key in made: return made[key]
    m = REF[refkey].copy(); m.name = '%s_%s' % (PFX, key)
    if refkey in SHADER_OVERRIDE and SHADER_OVERRIDE[refkey]: m['shader_type'] = SHADER_OVERRIDE[refkey]
    m['is_shared_asset'] = False
    nodes = m.node_tree.nodes
    images = images or {}
    for n in nodes:
        if n.type != 'TEX_IMAGE' or n.name in images: continue
        # GT500-specific maps (baked to the GT500's UV layout) go; generic shared HPR textures stay
        if n.name in BAKED or (n.image is not None and not getattr(n.image, 'is_shared_asset', False)): n.image = None
    for nm, im in images.items():
        if nm not in nodes:
            if im is None: continue
            n = nodes.new('ShaderNodeTexImage'); n.name = n.label = nm
        nodes[nm].image = im
    if refkey == 'HEAD':   # donor lamp reflection relies on its own normal map (removed) -> flat mirror "white blob" (Citizen)
        m['mReflectionControls'] = [0.0, 0.1, 5.0, 0.0]; m['mSpecularControls'] = [5.0, 0.85, 15.0, 1.0]
    for k, v in (props or {}).items(): m[k] = v
    made[key] = m; return m

PR = CFG['plate'] or (2.0, 3.0, 2.0, 3.0)   # Burnout plate rectangle in the body texture (u0, u1, v0, v1)
PLATE_RECT = (PR[0], PR[2])
def face_uvs(raw):
    """move a face by whole UV tiles so it sits in 0..1 (Burnout parts use both v -1..0 and v 0..1;
    HPR's UV3 is clamped, so every face has to land inside the 0..1 tile)"""
    # by the face CENTRE: Burnout lens faces start at u = -0.00001, a corner-based shift would throw them a whole tile over
    du = -math.floor(sum(u for u, v in raw) / len(raw)); dv = -math.floor(sum(v for u, v in raw) / len(raw))
    return [(u + du, v + dv) for u, v in raw]
def is_plate(uvs):
    """the plate quad itself: inside the plate corner AND spanning a real part of it (trim faces only pick one grey texel)"""
    if not all(PR[0] - 0.002 <= u <= PR[1] + 0.002 and PR[2] - 0.002 <= v <= PR[3] + 0.002 for u, v in uvs): return False
    us = [u for u, v in uvs]; vs = [v for u, v in uvs]
    return (max(us) - min(us)) > 0.05 or (max(vs) - min(vs)) > 0.03
def colour_at(im, uv):
    if im.name not in _samp: _samp[im.name] = (im.size[0], im.size[1], list(im.pixels))
    w, h, px = _samp[im.name]; x = int((uv[0] % 1) * w) % w; y = int((uv[1] % 1) * h) % h; i = (y * w + x) * 4
    return px[i:i + 4]
_samp = {}
def lens_coloured(dif, uvs):
    """red/blue paint at EVERY sample (corners pulled inwards + centre). Faces that are only partly coloured span lens AND
    white housing in the texture: they stay textured (a whole red triangle over the white segment looked wrong) and
    fix_lightbar_uvs mirrors them if their paint sits on the wrong side."""
    c = sum((Vector(u) for u in uvs), Vector((0, 0))) / len(uvs)
    pts = [tuple(c)] + [tuple((Vector(u) * 3 + c) / 4) for u in uvs]
    for u in pts:
        r, g, b, a = colour_at(dif, u)
        if not ((r > 0.25 and r > 1.4 * b) or (b > 0.25 and b > 1.4 * r)): return False
    return True
counts = collections.Counter()

def classify(m, centre, uvs):
    """-> (role, hpr material, uv transform or None)"""
    st = str(m.get('shader_type', '')) if m else ''
    dif = node_img(m, 'DiffuseTextureSampler')
    front = centre.y < 0
    # Preserve each source atlas and its UV layout, including asymmetric and clear sections.
    if mode == 'cop' and ('PoliceLights' in st or (centre.z > SIREN_Z and ('Light_Textured' in st or 'Decal_Textured_EnvMapped' in st))):
        if dif is None:
            raise ValueError('Missing source lightbar atlas on ' + m.name)
        return 'SOURCE_BAR', hpr('SourceBar_' + dif.name, 'TEXTURED', {'DiffuseTextureSampler': tex(dif, 'source_bar_' + dif.name)}), None
    if 'PaintGloss' in st:
        if CFG['plate'] and is_plate(uvs) and abs(centre.x) < 0.3 and centre.y > REAR_Y - 0.6:   # rear-centre plate only
            return 'PLATE', hpr('Plate', 'PLATE'), 'PROJECT'      # UVs re-made from the plate's 3D shape afterwards
        if CFG['paint'] == 'two':
            # HPR two-tone (non-wrap): mask alpha 0 = primary, 1 = secondary. Burnout alpha marks the stripes + roof.
            return 'PAINT', hpr('Paint', 'PAINT', {'DiffuseTextureSampler': tex(dif, 'paint_mask', stripe_mask(dif))}), None
        # HPR livery (non-wrap) = lerp(paint, texture, alpha): Burnout's own details stay, paint shows elsewhere
        # one HPR material per Burnout paint texture (Hawker/Tempesta have a real livery AND a 64x64 placeholder; sharing one
        # material put the placeholder over the whole body). Tiny placeholders = plain paint (alpha 0; bake_cop_livery fills cops).
        tiny = dif is not None and max(dif.size) <= 64
        def clear_a(px):
            q = px[:]
            for i in range(3, len(q), 4): q[i] = 0.0
            return q
        nm = dif.name if dif is not None else 'none'
        return 'LIVERY', hpr('Livery_' + nm, 'PAINT', {'DiffuseTextureSampler': tex(dif, 'paint_livery_' + nm, clear_a if tiny else None)}), None
    if 'CarGuts' in st: return 'INTERIOR', hpr('Interior', 'INTERIOR', {'DiffuseTextureSampler': tex(dif, 'interior', opaque)}), None
    if 'Window' in st:
        if m.name == '0D_32_2D_C0' or abs(centre.x) > 0.95: return 'MIRROR', hpr('Mirror', 'MIRROR'), None
        return 'WINDOW', hpr('Window', 'WINDOW'), None
    if 'Decal_Textured_EnvMapped' in st:      # lamp housings with Burnout's own emissive map (same UV as the atlas)
        em = node_img(m, 'EmissiveTextureSampler')
        lm = tex(em, 'lamp_emissive_' + em.name, opaque)
        if front:
            return 'LAMP', hpr('LampFront', 'HEAD', {'DiffuseTextureSampler': tex(dif, 'lights_' + dif.name, opaque), 'LightmapLightsTextureSampler': lm},
                               {'LightmappedLightsRedChannelColour': [1.0, 0.25, 0.0, 1.0], 'LightmappedLightsGreenChannelColour': [1.0, 0.97, 0.9, 1.0],
                                'LightmappedLightsBlueChannelColour': [1.0, 1.0, 1.0, 1.0], 'mSelfIlluminationMultiplier': [2.0, 0, 0, 0], 'mEmissiveAdditiveAmount': [0.1, 0, 0, 0]}), None
        return 'LAMP', hpr('LampRear', 'TAIL', {'DiffuseTextureSampler': tex(dif, 'lights_' + dif.name, opaque), 'LightmapLightsTextureSampler': lm},
                           {'LightmappedLightsRedChannelColour': [1.0, 0.05, 0.02, 1.0], 'LightmappedLightsGreenChannelColour': [0.55, 0.02, 0.01, 1.0],
                            'LightmappedLightsBlueChannelColour': [1.0, 1.0, 1.0, 1.0], 'mSelfIlluminationMultiplier': [2.0, 0, 0, 0], 'mEmissiveAdditiveAmount': [0.1, 0, 0, 0]}), None
    if 'Light_Textured' in st:                # lenses: no Burnout emissive -> just a slightly brighter lens
        if front:
            r, g, b, _a = colour_at(dif, sum((Vector(u) for u in uvs), Vector((0, 0))) / len(uvs))
            if r > 0.4 and g > 0.3 and b < 0.6 * min(r, g):   # yellow / amber lamps: never lit
                return 'LENS_AMBER', hpr('LensFrontAmber', 'HEAD', {'DiffuseTextureSampler': tex(dif, 'lights_' + dif.name, opaque), 'LightmapLightsTextureSampler': NO_GLOW},
                                         {'mSelfIlluminationMultiplier': [1.0, 0, 0, 0], 'mEmissiveAdditiveAmount': [0.0, 0, 0, 0]}), None
            return 'LENS', hpr('LensFront', 'HEAD', {'DiffuseTextureSampler': tex(dif, 'lights_' + dif.name, opaque), 'LightmapLightsTextureSampler': tex(dif, 'lens_glow_front_' + dif.name, lens_lightmap({1: 0.45}))},
                               {'LightmappedLightsGreenChannelColour': [1.0, 0.97, 0.9, 1.0], 'mSelfIlluminationMultiplier': [1.5, 0, 0, 0], 'mEmissiveAdditiveAmount': [0.05, 0, 0, 0]}), None
        return 'LENS', hpr('LensRear', 'TAIL', {'DiffuseTextureSampler': tex(dif, 'lights_' + dif.name, opaque), 'LightmapLightsTextureSampler': tex(dif, 'lens_glow_rear_' + dif.name, lens_lightmap({0: 0.8, 1: 0.35}))},
                           {'LightmappedLightsRedChannelColour': [1.0, 0.03, 0.01, 1.0], 'LightmappedLightsGreenChannelColour': [0.6, 0.03, 0.01, 1.0],
                            'mSelfIlluminationMultiplier': [1.5, 0, 0, 0], 'mEmissiveAdditiveAmount': [0.05, 0, 0, 0]}), None
    if 'Chrome' in st: return 'CHROME', hpr('Chrome', 'CHROME'), None
    if 'PlasticMatt' in st or 'BodypartsSkin' in st: return 'PLASTIC', hpr('Plastic', 'PLASTIC'), None
    if 'GreyScale_Decal' in st and dif is not None:
        return 'DECAL', hpr('Decal_' + dif.name, 'DECAL', {'DiffuseTextureSampler': tex(dif, 'decal_' + dif.name)}), None
    if dif is not None:
        return 'TEXTURED', hpr('Tex_' + dif.name, 'TEXTURED', {'DiffuseTextureSampler': tex(dif, 'tex_' + dif.name, opaque)}), None
    return 'PLASTIC', hpr('Plastic', 'PLASTIC'), None

# ---------------------------------------------------------------- body + interior: copy Burnout parts keeping their topology/normals
def src_normals(o, mat):
    """Burnout custom split normals, per (poly index, vertex index), transformed by mat"""
    me = o.data; me.calc_normals_split()
    nm = mat.to_3x3().inverted().transposed(); d = {}
    for p in me.polygons:
        for li in p.loop_indices:
            d[(p.index, me.loops[li].vertex_index)] = (nm @ me.loops[li].normal).normalized()
    return d
def apply_normals(me, nmap, mat):
    """set custom split normals from {(poly, vertex): world normal}, expressed through mat (object-local transform)"""
    nm = mat.to_3x3().inverted().transposed(); lst = []
    for p in me.polygons:
        for li in p.loop_indices:
            n = nmap.get((p.index, me.loops[li].vertex_index))
            lst.append(tuple((nm @ n).normalized()) if n is not None else (0.0, 0.0, 0.0))
    me.use_auto_smooth = True; me.auto_smooth_angle = math.pi
    me.normals_split_custom_set(lst)

def build_side(objs, want_interior):
    bm = bmesh.new(); mats = []; fnorm = []; plate_faces = []   # fnorm: per new face, [(BMVert, normal)]
    uvL = [bm.loops.layers.uv.new(n) for n in ('UVMap', 'UV2Map', 'UV3Map')]
    for o in objs:
        W = M @ o.matrix_world
        srcn = src_normals(o, W)
        src = bmesh.new(); src.from_mesh(o.data); src.faces.ensure_lookup_table()
        src.transform(W)
        if W.determinant() < 0: bmesh.ops.reverse_faces(src, faces=src.faces[:])
        su = src.loops.layers.uv.get('UVMap') or (src.loops.layers.uv[0] if src.loops.layers.uv else None)
        vmap = {}
        for f in src.faces:
            m = o.data.materials[f.material_index] if f.material_index < len(o.data.materials) else None
            uvs = face_uvs([tuple(l[su].uv) for l in f.loops]) if su else [(0.0, 0.0)] * len(f.loops)
            role, hm, uvfn = classify(m, f.calc_center_median(), uvs)
            if (role == 'INTERIOR') != want_interior: continue
            counts[role] += 1
            if hm not in mats: mats.append(hm)
            vs = []
            for v in f.verts:
                if v.index not in vmap: vmap[v.index] = bm.verts.new(v.co)
                vs.append(vmap[v.index])
            try: nf = bm.faces.new(vs)
            except ValueError: continue
            nf.material_index = mats.index(hm); nf.smooth = True
            fnorm.append([(vmap[v.index], srcn.get((f.index, v.index))) for v in f.verts])
            if uvfn == 'PROJECT': plate_faces.append(nf); uvfn = None
            for nl, uv in zip(nf.loops, uvs):
                if uvfn: uv = uvfn(uv)
                for L in uvL: nl[L].uv = uv
        src.free()
    if plate_faces:   # HPR plate texture: project the plate's 3D shape seen from behind (viewer's right = -x)
        pv = [l.vert.co for f in plate_faces for l in f.loops]
        x0, x1 = min(p.x for p in pv), max(p.x for p in pv); z0, z1 = min(p.z for p in pv), max(p.z for p in pv)
        for f in plate_faces:
            for l in f.loops:
                uv = ((x1 - l.vert.co.x) / (x1 - x0), (l.vert.co.z - z0) / (z1 - z0))
                for L in uvL: l[L].uv = uv
        log('plate projected: %d faces, %.3f x %.3f m' % (len(plate_faces), x1 - x0, z1 - z0))
    assert all(len(f.verts) == 3 for f in bm.faces), 'Burnout source should be all triangles'
    bm.verts.index_update(); bm.faces.index_update()
    nmap = {(fi, bv.index): n for fi, lst in enumerate(fnorm) for bv, n in lst}
    me = bpy.data.meshes.new('%s_%s' % (PFX, 'Interior' if want_interior else 'Body')); bm.to_mesh(me); bm.free()
    for hm in mats: me.materials.append(hm)
    vc = me.color_attributes.new('VColor1', 'BYTE_COLOR', 'CORNER')
    for d in vc.data: d.color = (1, 1, 1, 1)
    me['_nmap'] = 0   # marker only
    _NMAPS[me.name] = nmap
    return me
_NMAPS = {}

def attach(me, empty, name, local=None):
    if local is not None:
        me.transform(local)
        if local.determinant() < 0: me.flip_normals()
    ob = bpy.data.objects.new(name, me)
    for c in empty.users_collection: c.objects.link(ob)
    ob.parent = empty; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = Matrix.Identity(4)
    ob['renderable_index'] = 0; ob['is_shared_asset'] = False
    for k in ('flags0', 'flags1'):
        if k in ob: del ob[k]
    vs = [v.co for v in me.vertices]
    mn = Vector(map(min, *[tuple(v) for v in vs])); mx = Vector(map(max, *[tuple(v) for v in vs]))
    ob['object_center'] = list((mn + mx) / 2); ob['object_radius'] = (mx - mn).length / 2
    per = collections.defaultdict(set)
    for p in me.polygons: per[p.material_index].update(p.vertices)
    return ob, max((len(v) for v in per.values()), default=0)

def keep_lod0_states(e):
    """vanilla state table; every visible state points at the only renderable (0), hidden states stay hidden"""
    e['renderable_indices'] = [255 if x in (255, -1) else 0 for x in e['renderable_indices']]

body_parts = sorted([e for e in gcol.objects if e.type == 'EMPTY'], key=lambda e: e['object_index'])
for e in body_parts:
    for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
    keep_lod0_states(e)
for e, want_int, nm in ((body_parts[0], False, PFX + '_Body'), (body_parts[1], True, PFX + '_Interior')):
    me = build_side(parts, want_int)
    nmap = _NMAPS[me.name]; del me['_nmap']
    ob, worst = attach(me, e, nm, e.matrix_world.inverted())
    apply_normals(me, nmap, e.matrix_world.inverted())
    log('%s: %d tris, %d materials, worst verts/material %d' % (nm, len(ob.data.polygons), len(ob.data.materials), worst))
log('face roles', dict(counts))
_b = bpy.data.objects[PFX + '_Body']
for i, m in enumerate(_b.data.materials):
    if m.name.endswith('_Plate'):
        fs = [p for p in _b.data.polygons if p.material_index == i]
        pts = [_b.matrix_world @ v.co for p in fs for v in [_b.data.vertices[k] for k in p.vertices]]
        lo = Vector(map(min, *[tuple(p) for p in pts])); hi = Vector(map(max, *[tuple(p) for p in pts]))
        log('plate: %d faces, area %.4f m2, box %s..%s' % (len(fs), sum(p.area for p in fs), tuple(round(x, 2) for x in lo), tuple(round(x, 2) for x in hi)))

# ---------------------------------------------------------------- wheels: Burnout 5-spoke rim + Burnout tyre, vanilla disc/caliper
def wrole(e):
    sh = [m.get('shader_type', '') for c in e.children if c.type == 'MESH' for m in c.data.materials if m]
    if not e['spinnable']: return 'Caliper'
    if any(s == 'Vehicle_Tyre' for s in sh): return 'Tyre'
    if any('Brakedisc' in s for s in sh): return 'Disc'
    return 'Rim'
wm = wheel_src.data
def _has_tyre(o): return any(m and 'Tyre' in str(m.get('shader_type', '')) for m in o.data.materials)
# some Burnout wheels (Citizen 8Spoke_06) keep the tyre only in renderable 1: rim from LOD0, tyre from the first mesh that has one
tyre_src = wheel_src if _has_tyre(wheel_src) else min((c for c in wheel_emp.children if c.type == 'MESH' and _has_tyre(c)), key=lambda c: c.get('renderable_index', 99))
log('wheel tyre source', tyre_src.name, len(tyre_src.data.polygons), 'faces')
# several Burnout materials use the tyre shader: the real tyre plus the brake disc / caliper atlas (1E_08_0D_93).
# The tyre is the one with the most faces; only its faces are kept (Uberschall got the disc atlas on its tyres).
_tc = collections.Counter(tyre_src.data.materials[p.material_index].name for p in tyre_src.data.polygons
                          if tyre_src.data.materials[p.material_index] and 'Tyre' in str(tyre_src.data.materials[p.material_index].get('shader_type', '')))
tyre_bpr = bpy.data.materials[_tc.most_common(1)[0][0]] if _tc else next(m for m in tyre_src.data.materials if m and 'Tyre' in str(m.get('shader_type', '')))
log('tyre material', tyre_bpr.name, dict(_tc))
rim_bprs = {m.name for m in wm.materials if m and 'WheelChrome' in str(m.get('shader_type', ''))}
rim_bpr = next(m for m in wm.materials if m and m.name in rim_bprs)
TYRE_M = hpr('Tyre', 'TYRE', {'DiffuseTextureSampler': tex(node_img(tyre_bpr, 'DiffuseTextureSampler'), 'tyre'),
                              'BlurDiffuseTextureSampler': tex(node_img(tyre_bpr, 'BlurDiffuseTextureSampler'), 'tyre_blur'),
                              'NormalTextureSampler': None, 'BlurNormalTextureSampler': None})
RIM_M = hpr('Rim', 'RIM', {'DiffuseTextureSampler': tex(node_img(rim_bpr, 'DiffuseTextureSampler'), 'rim', opaque), 'SpecularAndAOTextureSampler': None})
# outward side of the Burnout unit wheel: where the hub/spoke faces sit along its axle (local x)
hub = [p.center.x for p in wm.polygons if wm.materials[p.material_index].name in rim_bprs and math.hypot(p.center.y, p.center.z) < 0.2]
hub_x = sum(hub) / len(hub) if hub else 0.0
log('Burnout wheel: hub faces at local x %.3f (sign = outer side)' % hub_x)

def wheel_mesh(side_spec, outward_sign, name):
    """Burnout wheel (tyre + rim) at the spec's size, in HPR space, hub pointing to outward_sign on x; returns {role: mesh}, centre"""
    sp = specs[side_spec]
    S = Matrix.Diagonal((sp.scale[0], sp.scale[1], sp.scale[2], 1.0))
    # Burnout's own orientation: a deep-dish wheel, spokes sunk deep (local +x = outside, spokes at +0.28 of +-0.5)
    flip = Matrix.Diagonal((-1.0 if hub_x < 0 else 1.0, 1, 1, 1))
    res = {}
    for role, keepset in (('Tyre', {tyre_bpr.name}), ('Rim', rim_bprs)):
        so = tyre_src if role == 'Tyre' else wheel_src; wm = so.data
        wn = src_normals(so, S @ flip)   # Burnout custom normals in the canonical (hub-out) wheel space
        b = bmesh.new(); b.from_mesh(wm); b.faces.ensure_lookup_table()
        pre = {f: [(v, wn.get((f.index, v.index))) for v in f.verts] for f in b.faces if wm.materials[f.material_index].name in keepset}
        for f in [f for f in b.faces if wm.materials[f.material_index].name not in keepset]: b.faces.remove(f)
        for v in [v for v in b.verts if not v.link_faces]: b.verts.remove(v)
        b.transform(S @ flip)
        if flip.determinant() < 0: bmesh.ops.reverse_faces(b, faces=b.faces[:])
        if outward_sign < 0:
            b.transform(Matrix.Diagonal((-1, 1, 1, 1))); bmesh.ops.reverse_faces(b, faces=b.faces[:])
        su = b.loops.layers.uv.get('UVMap') or b.loops.layers.uv[0]
        extra = [b.loops.layers.uv.new(n) for n in ('UV2Map', 'UV3Map')]
        for f in b.faces:
            new = face_uvs([tuple(l[su].uv) for l in f.loops])
            for l, uv in zip(f.loops, new):
                l[su].uv = uv
                for L in extra: l[L].uv = uv
        b.verts.index_update(); b.faces.index_update()
        nmap = {(f.index, v.index): n for f in b.faces for v, n in pre[f]}
        for f in b.faces: f.smooth = True; f.material_index = 0
        me = bpy.data.meshes.new('%s_%s_%s' % (PFX, role, name)); b.to_mesh(me); b.free()
        _NMAPS[me.name] = nmap
        for u in list(me.uv_layers):
            if u.name not in ('UVMap', 'UV2Map', 'UV3Map'): me.uv_layers.remove(u)
        me.materials.clear(); me.materials.append(TYRE_M if role == 'Tyre' else RIM_M)
        vc = me.color_attributes.new('VColor1', 'BYTE_COLOR', 'CORNER')
        for d in vc.data: d.color = (1, 1, 1, 1)
        res[role] = me
    centre = (M @ sp.matrix_world).translation.copy()
    return res, centre, sp.scale[1] / 2, sp.scale[0]

for axle, side in (('rear', 'RR'), ('front', 'FR')):
    rights, lefts = emp[axle + 'right'], emp[axle + 'left']
    out_sign = 1.0 if rights[0].matrix_world.translation.x >= 0 else -1.0
    meshes, centre, R, width = wheel_mesh(side, 1.0, axle)
    rim_r = max(math.hypot(v.co.y, v.co.z) for v in meshes['Rim'].vertices)
    log('%s wheel: tyre radius %.3f width %.3f rim radius %.3f, right side x sign %+d' % (axle, R, width, rim_r, out_sign))
    for e in rights + lefts:
        m = e.matrix_world.copy(); m.translation = Vector((math.copysign(abs(centre.x), m.translation.x), centre.y, centre.z)); e.matrix_world = m
    bpy.context.view_layer.update()
    built = {}
    for e in rights:
        r = wrole(e); rot = e.matrix_world.to_3x3().to_4x4()
        # wheel meshes are authored hub-out along +x in world; express them in the empty's local space
        to_local = rot.inverted() @ Matrix.Diagonal((out_sign, 1, 1, 1))
        if r in ('Tyre', 'Rim'):
            for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
            me = meshes[r].copy()
            ob, _ = attach(me, e, '%s_%s_%s' % (PFX, r, axle), to_local)
            apply_normals(me, _NMAPS[meshes[r].name], to_local)
            built[r] = ob
        else:   # vanilla disc / caliper, shrunk if needed to sit inside the Cavalry rim barrel
            keep = [c for c in e.children if c.get('renderable_index') == 0]
            for c in list(e.children):
                if c not in keep: bpy.data.objects.remove(c, do_unlink=True)
            t = keep[0]; me = t.data.copy(); t.data = me; t.name = '%s_%s_%s' % (PFX, r, axle)
            rr = max(math.hypot(v.co.y, v.co.z) for v in me.vertices)
            k = min(1.0, (rim_r * 0.80) / rr)
            if k < 1.0:
                for v in me.vertices: v.co.y *= k; v.co.z *= k
            built[r] = t
            log('  %s %s: vanilla radius %.3f scale %.3f' % (axle, r, rr, k))
        keep_lod0_states(e)
    # push the vanilla disc + caliper inboard until they sit behind the Cavalry's (shallow) spoke face
    bpy.context.view_layer.update()
    cx = built['Rim'].matrix_world.translation.x
    def outward(ob):
        W = ob.matrix_world
        return [((W @ v.co).x - cx) * out_sign for v in ob.data.vertices], [math.hypot((W @ v.co).y - centre.y, (W @ v.co).z - centre.z) for v in ob.data.vertices]
    # spokes are long quads (vertices only at hub and barrel), so measure spoke FACES by their centre radius
    Wr = built['Rim'].matrix_world; rme = built['Rim'].data
    spoke_inner = min(((Wr @ rme.vertices[k].co).x - cx) * out_sign for p in rme.polygons
                      if 0.06 < math.hypot((Wr @ p.center).y - centre.y, (Wr @ p.center).z - centre.z) < rim_r * 0.8 for k in p.vertices)
    for r in ('Caliper', 'Disc'):
        ob = built.get(r)
        if not ob: continue
        s, _ = outward(ob); over = max(s) - (spoke_inner - 0.012)
        if over > 0:
            e = ob.parent; rot = e.matrix_world.to_3x3()
            d_local = rot.inverted() @ Vector((-out_sign * over, 0.0, 0.0))
            ob.data.transform(Matrix.Translation(d_local))
        log('  %s %s: outermost %.3f, spoke face inner side %.3f -> moved inboard %.3f m' % (axle, r, max(s), spoke_inner, max(over, 0)))
    for e in lefts:   # left side reuses the right mesh through the mirrored vanilla empty (NAME.001 convention)
        r = wrole(e); src = built[r]
        for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
        ob = bpy.data.objects.new(src.name + '.001', src.data)
        for c in e.users_collection: c.objects.link(ob)
        ob.parent = e; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = Matrix.Identity(4)
        for k in ('renderable_index', 'is_shared_asset', 'object_center', 'object_radius'):
            if k in src: ob[k] = src[k]
        keep_lod0_states(e)

# ---------------------------------------------------------------- brake discs + calipers: hidden by the deep-dish rims -> removed
gone = []
for e in [e for e in wcol.objects if e.type == 'EMPTY' and e.get('placement') and wrole(e) in ('Disc', 'Caliper') and not CFG.get('brakes')]:
    for c in list(e.children): bpy.data.objects.remove(c, do_unlink=True)
    gone.append(e.name); bpy.data.objects.remove(e, do_unlink=True)
log('removed brake disc/caliper parts:', sorted(gone))
left_parts = sorted((e['object_index'], e['placement'], wrole(e)) for e in wcol.objects if e.type == 'EMPTY' and e.get('placement'))
log('wheel parts kept:', left_parts)

# ---------------------------------------------------------------- Blender viewport: mirror the HPR shaders (from the disassembly)
# The exporter only reads the named *TextureSampler image nodes and the custom properties; everything else here is display only.
PREVIEW_PAINT = {'racer': ((0.50, 0.03, 0.03), (0.85, 0.85, 0.85)), 'cop': ((0.02, 0.02, 0.02), (0.02, 0.02, 0.02))}[mode]
def viewport(m):
    st = str(m.get('shader_type', '')); nt = m.node_tree; N = nt.nodes; Lk = nt.links
    tex_nodes = {n.name: n for n in N if n.type == 'TEX_IMAGE'}
    for n in list(N):
        if n.type != 'TEX_IMAGE': N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
    b = N.new('ShaderNodeBsdfPrincipled'); b.name = b.label = m.name; b.location = (600, 0); Lk.new(b.outputs[0], out.inputs[0])
    md = list(m.get('materialDiffuse', m.get('mMaterialDiffuse', [0.5, 0.5, 0.5, 1.0])))[:3]
    b.inputs['Base Color'].default_value = (*md, 1.0)
    def T(name, uv='UVMap'):
        n = tex_nodes.get(name)
        if n is None or n.image is None: return None
        u = N.new('ShaderNodeUVMap'); u.uv_map = uv; Lk.new(u.outputs[0], n.inputs[0]); return n
    def lerp(a_rgb, tex):   # HPR: lerp(constant, tex.rgb, tex.a)
        mx = N.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (*a_rgb, 1)
        Lk.new(tex.outputs[1], mx.inputs[0]); Lk.new(tex.outputs[0], mx.inputs[2]); return mx.outputs[0]
    m.blend_method = 'OPAQUE'; m.shadow_method = 'OPAQUE'; m.use_backface_culling = False
    if 'PaintGloss' in st:
        d = T('DiffuseTextureSampler', 'UV3Map'); p, s2 = PREVIEW_PAINT
        if d is not None and 'Two_PaintGloss' in st:
            mx = N.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (*p, 1); mx.inputs[2].default_value = (*s2, 1)
            Lk.new(d.outputs[1], mx.inputs[0]); Lk.new(mx.outputs[0], b.inputs['Base Color'])
        elif d is not None: Lk.new(lerp(p, d), b.inputs['Base Color'])
        else: b.inputs['Base Color'].default_value = (*p, 1)
        b.inputs['Roughness'].default_value = 0.15; b.inputs['Clearcoat'].default_value = 1.0
    elif 'Glass_LocalEmissive' in st:
        c = list(m.get('gEmissiveColour', [1, 0, 0, 1]))[:3]; k = max(c) or 1.0; c = (c[0] / k, c[1] / k, c[2] / k)
        b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Emission'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 2.0
    elif 'Glass' in st:
        g = list(m.get('mGlassColour', [0, 0, 0, 1]))[:3]
        b.inputs['Base Color'].default_value = (*g, 1); b.inputs['Roughness'].default_value = 0.0; b.inputs['Alpha'].default_value = 0.45
        m.blend_method = 'BLEND'; m.shadow_method = 'NONE'
    elif st == 'Vehicle_Opaque_Reflective':
        b.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.0
    elif 'Emissive_AO' in st and 'Textured' in st and not st.startswith('Vehicle_1Bit'):   # lamps (+ plate): lightmap glow
        d = T('DiffuseTextureSampler'); lm = T('LightmapLightsTextureSampler')
        if d is not None: Lk.new(lerp(md, d), b.inputs['Base Color'])
        if lm is not None:
            sep = N.new('ShaderNodeSeparateColor'); Lk.new(lm.outputs[0], sep.inputs[0]); acc = None
            for i, key in enumerate(('LightmappedLightsRedChannelColour', 'LightmappedLightsGreenChannelColour', 'LightmappedLightsBlueChannelColour')):
                c = list(m.get(key, [0, 0, 0, 1]))[:3]
                mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0; mul.inputs[2].default_value = (*c, 1)
                Lk.new(sep.outputs[i], mul.inputs[1])
                if acc is None: acc = mul
                else:
                    add = N.new('ShaderNodeMixRGB'); add.blend_type = 'ADD'; add.inputs[0].default_value = 1.0
                    Lk.new(acc.outputs[0], add.inputs[1]); Lk.new(mul.outputs[0], add.inputs[2]); acc = add
            Lk.new(acc.outputs[0], b.inputs['Emission'])
            b.inputs['Emission Strength'].default_value = min(3.0, list(m.get('mSelfIlluminationMultiplier', [1.0]))[0])
        b.inputs['Roughness'].default_value = 0.2
    elif st.endswith('Normalmapped_Reflective_AO') or (st == 'Vehicle_Opaque_Emissive_Reflective_AO'):
        b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.08; b.inputs['Base Color'].default_value = (0.85, 0.85, 0.87, 1)
    else:
        d = T('DiffuseTextureSampler')
        if d is not None:
            if '1Bit' in st or 'Alpha' in st:
                Lk.new(d.outputs[0], b.inputs['Base Color']); Lk.new(d.outputs[1], b.inputs['Alpha']); m.blend_method = 'CLIP'; m.shadow_method = 'CLIP'
            elif 'Wheel' in st or 'Tyre' in st:
                Lk.new(d.outputs[0], b.inputs['Base Color'])
                if 'Wheel_Opaque' in st: b.inputs['Metallic'].default_value = 0.8; b.inputs['Roughness'].default_value = 0.2
                else: b.inputs['Roughness'].default_value = 0.85
            else: Lk.new(lerp(md, d), b.inputs['Base Color'])
        if 'Phong' in st: b.inputs['Roughness'].default_value = 0.7
    # unused sampler slots stay (empty) for the exporter, parked out of the way
    for i, n in enumerate(tex_nodes.values()): n.location = (-400, -250 * i); n.extension = 'REPEAT'
for m in bpy.data.materials:
    if m.users and m.name.startswith(PFX) and m.node_tree: viewport(m)

# ---------------------------------------------------------------- remove everything Burnout + unused vanilla
keep = set(o for c in [veh] + list(veh.children_recursive) for o in c.objects)
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if c != veh and c not in veh.children_recursive: bpy.data.collections.remove(c)
for m in list(bpy.data.materials):
    if m.is_grease_pencil and m.users == 0: bpy.data.materials.remove(m)
for _ in range(4): bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
BPR_KEYS = ('part_volume_id', 'NumStates', 'is_shattered_glass', 'GameExplorerIndex', 'WheelSide', 'lod_distance', 'is_caliper')
left = [o.name for o in bpy.data.objects if any(k in o.keys() for k in BPR_KEYS)]
left += [m.name for m in bpy.data.materials if any('ShaderConstants' in k or 'ShaderNamesHash' in k for k in m.keys())]
log('datablocks still carrying Burnout properties:', left)
for m in sorted(bpy.data.materials, key=lambda m: m.name):
    if m.users and m.name.startswith(PFX):
        tx = ['%s=%s(%dx%d)' % (n.name, n.image.name, *n.image.size) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        log('MAT %-22s %-66s %s' % (m.name, m.get('shader_type'), tx))
bpy.ops.wm.save_as_mainfile(filepath=out_path)
open(os.path.splitext(out_path)[0] + '_build_log.txt', 'w').write('\n'.join(LOG))
log('SAVED', out_path)
