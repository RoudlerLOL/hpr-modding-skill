"""Turn materials into real HPR materials copied from the tuned Huracan Performante / Chiron library (in place).
Usage:
  blender -b <build.blend> --python apply_preset.py -- list
  blender -b <build.blend> --python apply_preset.py -- suggest                      (role guess per material, from names)
  blender -b <build.blend> --python apply_preset.py -- map <map.json> [--save]      ({"<material>": "<role>" or {"role": r, "channel": "G"}})
  blender -b <build.blend> --python apply_preset.py -- <role> <material> [...] [--channel G|RG|B|RGB|R] [--save]
Options: --textures <dir> (default <blend folder>\\textures\\build)
What it does per material: copies HPR_<role> from references/materials/hpr_materials.blend (full node tree + every HPR value),
keeps the car's own colour texture in the diffuse sampler (or a solid PNG of its colour if it has none), gives lit lamps a solid
4x4 lightmap for their channel, points game-library textures at your game library, swaps it in everywhere the old material
was used (same name), and tags it hpr_preset=<role> (audit_build.py checks the tag). Back up the blend first."""
import bpy, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
LAMP_CH = {'G': (0, 1, 0, 1), 'RG': (1, 1, 0, 1), 'B': (0, 0, 1, 1), 'RGB': (1, 1, 1, 1), 'R': (1, 0, 0, 1)}
DEFAULT_CH = {'lit_lamp': 'G', 'headlight_lens': 'G', 'taillight_red': 'RG', 'lit_lamp_reverse': 'B'}
KEEP_LIB_DIFFUSE = {'plate'}                    # only the plate keeps a library colour texture (the game plate)
W = r'(?:^|[^a-z])'; E = r'(?:[^a-z]|$)'     # whole-word edges ("Recycled" must not match "led")
SUGGEST = [('windscreen', r'windscreen|windshield|front_?glass'),
           ('red_tail_glass', r'(tail|rear|brake).*(glass|lens|cover)|(glass|lens|cover).*(tail|rear)|red.*(glass|cover)'),
           ('headlight_glass', r'(head|front|clear).*(glass|lens|cover)|lamp_?cover|light_?cover'),
           ('windscreen', r'glass|window'), ('mirror', r'mirror'),   # ALL cabin glass = the windscreen material
           ('unlit_lamp', r'housing|unlit|bezel|indicator|blinker|turn_?signal|repeater|reflector'),
           ('lit_lamp_reverse', r'revers'), ('taillight_red', r'tail|brake'),
           ('lit_lamp', W + r'(light|lights|lamp|led|drl|head|headlight)' + E + r'|light|lamp'),
           ('tyre', r'tyre|tire|rubber'), ('brake_disc', r'disc|disk|rotor'), ('caliper', r'cal+iper'), ('rim', r'rim|wheel'),
           ('plate', r'licen[cs]e|' + W + r'plate'), ('badge', r'badge|logo|emblem|wordmark|lettering'), ('carbon', r'carbon'),
           ('interior', r'interior|seat|cabin|dash|belt|steering'), ('underside', r'under|chassis|engine|exhaust'),
           ('trim_1bit', r'grille|grill|mesh|vent'), ('paint', r'paint'), ('textured_trim', r'base|coloured|colored|textured|trim')]

def library_role(role):
    t = bpy.data.materials.get('HPR_' + role)
    if t is None:
        with bpy.data.libraries.load(H.MATLIB, link=False) as (df, dt):
            if 'HPR_' + role not in df.materials: raise SystemExit('ERR unknown role %r (run: list)' % role)
            dt.materials = ['HPR_' + role]
        t = dt.materials[0]; t.use_fake_user = True
        for n in t.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None and n.image.get('is_shared_asset'):
                n.image = H.lib_image(n.image.name.split('.')[0])
    return t

def apply(target_name, role, channel=None):
    old = bpy.data.materials.get(target_name)
    if old is None: print('ERR no material', target_name); return False
    tdir = H.texture_dir(flags)
    src_img = H.base_image(old); src_col = H.base_colour(old)
    if src_img is not None and H.is_normal_map(src_img, old):
        print('GUARD %s: %s is a NORMAL MAP, never used as colour; using the material colour instead' % (target_name, src_img.name))
        src_img = None
    new = library_role(role).copy(); new.use_fake_user = False; nodes = new.node_tree.nodes
    # only game-generic library maps (and part-specific ones for their own role) survive; the reference car's own maps never do
    allowed = set(H.GENERIC_LIB) | H.ROLE_LIB.get(role, set())
    for n in nodes:
        if n.type == 'TEX_IMAGE' and n.image is not None and n.image.name.split('.')[0] not in allowed:
            print('NOTE %s: removed reference texture %s from %s' % (target_name, n.image.name, n.name)); n.image = None
    d = nodes.get('DiffuseTextureSampler')
    if d is not None and role not in KEEP_LIB_DIFFUSE:
        if src_img is not None: d.image = src_img
        else: d.image = H.solid_image(src_col, tdir); print('NOTE %s: no colour texture, made a solid %s from its colour' % (target_name, d.image.name))
    for slot in H.AO_SLOTS:   # AO must never be black (a black AO renders the whole part black in game)
        ao = nodes.get(slot)
        if ao is not None and (ao.image is None or H.is_black_texture(ao.image)):
            ao.image = H.lib_image(H.WHITE_AO)
    if role == 'tyre' and nodes.get('BlurDiffuseTextureSampler') is not None and d is not None:
        nodes['BlurDiffuseTextureSampler'].image = d.image
    lm = nodes.get('LightmapLightsTextureSampler')
    ch = channel or DEFAULT_CH.get(role)
    if d is not None and d.image is not None and (role == 'taillight_red' or ch in ('R', 'RG')) and not H.is_red_texture(d.image):
        # a tail/brake lamp texture that is white (the red came from the glass in front of it) reads WHITE when off and glows PINK
        d.image = H.red_tint_image(d.image, tdir)
        print('NOTE %s: tail/brake lamp texture was not red -> red-tinted copy %s (detail kept)' % (target_name, d.image.name))
    if lm is not None and ch:
        lm.image = H.solid_image(LAMP_CH[ch], tdir); print('NOTE %s: lightmap %s = %s' % (target_name, lm.image.name, ch))
    elif lm is not None and lm.image is None and role == 'plate':
        lm.image = H.solid_image((0, 0.11, 0, 1), tdir, size=16, gradient=(1, 0.11, 0.29))
    new['hpr_preset'] = role
    if ch: new['hpr_lamp_channel'] = ch
    old.user_remap(new); name = old.name; bpy.data.materials.remove(old)
    if not H.HEX.match(name):
        newname = H.new_hex_id(); print('NOTE %s renamed %s (the exporter only accepts hex IDs)' % (name, newname)); name = newname
    new.name = name
    print('FIX %s <- %s (%s)%s' % (name, role, new.get('hpr_preset_source'), ' channel ' + ch if ch else ''))
    return True

if not pos or pos[0] == 'list':
    with bpy.data.libraries.load(H.MATLIB) as (df, dt): roles = sorted(m[4:] for m in df.materials if m.startswith('HPR_'))
    presets = json.load(open(os.path.join(H.SKILL, 'references', 'materials', 'presets.json'), encoding='utf-8'))
    for r in roles: print('PRESET %-18s %s' % (r, presets.get(r, {}).get('notes', '')))
    sys.exit(0)

if pos[0] == 'suggest':
    used = {s.material for o in H.collection_meshes(H.veh_collection()) for s in o.material_slots if s.material}
    for m in sorted(used, key=lambda m: m.name):
        if m.get('hpr_preset') or m.get('shader_type') == 'Vehicle_Tyre': continue    # stock tyres keep their stock material
        role = next((r for r, rx in SUGGEST if re.search(rx, m.name, re.I)), None)
        if role is None and H.base_image(m) is not None:
            role = next((r for r, rx in SUGGEST if re.search(rx, H.base_image(m).name, re.I)), None)
        role = role or '?'
        print('SUGGEST %-50s -> %s' % (m.name[:50], role))
    print('NOTE copy these into a map.json, fix the "?" and wrong guesses (use classify_lamps.py for lamp roles), then run: map map.json')
    sys.exit(0)

done = 0
if pos[0] == 'map':
    mp = json.load(open(pos[1], encoding='utf-8'))
    for mat, v in mp.items():
        role, ch = (v, None) if isinstance(v, str) else (v['role'], v.get('channel'))
        done += apply(mat, role, ch)
else:
    for mat in pos[1:]:
        done += apply(mat, pos[0], flags.get('--channel') if isinstance(flags.get('--channel'), str) else None)

for m in [m for m in bpy.data.materials if m.name.startswith('HPR_') and m.use_fake_user and m.users <= 1]:
    bpy.data.materials.remove(m)   # drop unused library templates (never a real material)
if done: H.save(flags)
if done and '--save' not in flags: print('NOTE not saved (add --save)')
