"""Turn materials into real HPR materials copied from the tuned Huracan Performante / Chiron library (in place).
Usage:
  blender -b <build.blend> --python apply_preset.py -- list
  blender -b <build.blend> --python apply_preset.py -- suggest                      (role guess per material, from names)
  blender -b <build.blend> --python apply_preset.py -- map <map.json> [--save]      ({"<material>": "<role>" or {"role": r, "channel": "G"}})
  blender -b <build.blend> --python apply_preset.py -- <role> <material> [...] [--channel G|RG|B|RGB|R] [--tint #RRGGBB] [--save]
  --tint (or "tint" in map.json): the user's lamp colour - tinted copy of the lamp texture + that channel's glow colour
  (e.g. headlights #CFE8FF icy white / #FFD27A warm yellow; tail lamps default to a red texture automatically).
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
DEFAULT_CH = {'lit_lamp': 'G', 'headlight_lens': 'G', 'taillight_red': 'G', 'lit_lamp_reverse': 'B'}   # taillight_red: tail only (red glow); brake = channel R; both = RG
NORMAL_ROLES = {'trim_1bit', 'tyre', 'carbon', 'exhaust', 'interior', 'badge', 'rim', 'caliper', 'textured_trim'}   # get a normal (converted or generated)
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
           ('interior', r'interior|seat|cabin|dash|belt|steering|upholster|leather|alcantara|headliner|carpet'), ('engine_bay', r'engine|motor|intake|manifold'), ('underside', r'under|chassis|exhaust'),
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

def apply(target_name, role, channel=None, tint=None):
    old = bpy.data.materials.get(target_name)
    if old is None: print('ERR no material', target_name); return False
    tdir = H.texture_dir(flags)
    nb = H.bake_mapping_into_uvs(old)   # tiling/offset of a Mapping node (e.g. carbon weave) baked into UVMap: else warped in game
    if nb: print('NOTE %s: Mapping-node tiling baked into the UVs of %d faces' % (target_name, nb))
    src_img = H.base_image(old); src_col = H.base_colour(old); src_nrm = H.source_normal_image(old)
    was = H.effective_colour(old)   # what the part looks like NOW: the new material must keep this colour
    if role not in ('taillight_red', 'glass', 'windscreen', 'side_windows', 'red_tail_glass', 'headlight_glass'):
        lifted = H.no_null_black(was)   # pure black = NULL BLACK in game (flat hole, no shading): lift to the black floor
        if lifted != tuple(was): print('NOTE %s: colour %s is null black -> lifted to %s' % (target_name, tuple(round(x, 3) for x in was), tuple(round(x, 3) for x in lifted)))
        was = lifted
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
        if src_img is not None:
            d.image = src_img
            st0 = H.image_stats(src_img)
            if st0 and H.luminance(st0[:3]) < H.BLACK_FLOOR * 0.5 and role not in ('taillight_red',) and max(src_img.size) <= 64:   # a solid black swatch of its own
                d.image = H.solid_image((*H.no_null_black(st0[:3]), 1), tdir); print('NOTE %s: own texture %s is a NULL BLACK swatch -> solid %s at the black floor' % (target_name, src_img.name, d.image.name))
        else:   # no texture of its own: keep the colour it HAD (a black library texture = matte black), never the white preview colour
            d.image = H.solid_image((*was, 1), tdir); print('NOTE %s: no colour texture, made a solid %s of its current colour %s' % (target_name, d.image.name, tuple(round(x, 3) for x in was)))
        now = H.image_stats(d.image)
        if now and abs(H.luminance(now[:3]) - H.luminance(was)) > 0.35 and role not in ('taillight_red', 'badge', 'wheel_decal'):
            print('GUARD %s: colour would jump %s -> %s (e.g. black trim turning white): kept the current colour' % (target_name, tuple(round(x, 2) for x in was), tuple(round(x, 2) for x in now[:3])))
            d.image = H.solid_image((*was, 1), tdir)
    if role in ('gloss_black', 'carbon_gloss') and d is not None and d.image is not None:
        d.image = H.relevel_image(d.image, tdir, 'gloss' if role == 'gloss_black' else 'carbon'); print('NOTE %s: own texture relevelled for %s -> %s' % (target_name, role, d.image.name))
    for slot in H.AO_SLOTS:   # AO must never be black (a black AO renders the whole part black in game)
        ao = nodes.get(slot)
        if ao is not None and (ao.image is None or H.is_black_texture(ao.image)):
            ao.image = H.lib_image(H.WHITE_AO)
    solid = old.get('hpr_badge_solid')
    if solid: new['hpr_badge_solid'] = solid   # a shaped badge plate stays solid (make_badges.py KEEP)
    if role in ('badge', 'wheel_decal') and not solid and d is not None and d.image is not None and not d.image.get('is_shared_asset'):
        img, clear = H.cutout_image(d.image, tdir)   # badges/decals must be cut-outs: no transparency = a solid (chrome) rectangle
        if img is not d.image: d.image = img; print('NOTE %s: badge/decal texture had no transparency -> cut-out %s (%.0f%% transparent)' % (target_name, img.name, clear * 100))
        new['hpr_cutout'] = True
    nn = nodes.get('NormalTextureSampler')
    if nn is not None and nn.image is None and role in NORMAL_ROLES:
        if src_nrm is not None:
            nn.image = H.hpr_normal_image(tdir, src=src_nrm); print('NOTE %s: source normal map %s converted to HPR format %s' % (target_name, src_nrm.name, nn.image.name))
        elif d is not None and d.image is not None and not d.image.get('is_shared_asset'):
            nn.image = H.hpr_normal_image(tdir, colour=d.image); print('NOTE %s: normal map %s generated from its texture' % (target_name, nn.image.name))
    if role == 'tyre' and nodes.get('BlurNormalTextureSampler') is not None and nn is not None and nn.image is not None:
        nodes['BlurNormalTextureSampler'].image = nn.image
    if role == 'tyre' and nodes.get('BlurDiffuseTextureSampler') is not None and d is not None:
        nodes['BlurDiffuseTextureSampler'].image = d.image
    lm = nodes.get('LightmapLightsTextureSampler')
    ch = channel or DEFAULT_CH.get(role)
    if d is not None and d.image is not None and (role == 'taillight_red' or ch in ('R', 'RG')) and not H.is_red_texture(d.image):
        # a tail/brake lamp texture that is white (the red came from the glass in front of it) reads WHITE when off and glows PINK
        d.image = H.red_tint_image(d.image, tdir)
        print('NOTE %s: tail/brake lamp texture was not red -> red-tinted copy %s (detail kept)' % (target_name, d.image.name))
    if tint and d is not None and d.image is not None:   # the user's lamp colour: tinted texture + glow colour of its channel
        lin = H.hex_to_linear(tint); d.image = H.tint_image(d.image, tdir, lin)
        for c, prop in (('R', 'LightmappedLightsRedChannelColour'), ('G', 'LightmappedLightsGreenChannelColour'), ('B', 'LightmappedLightsBlueChannelColour')):
            if ch and c in ch: new[prop] = [*lin, 1.0]
        new['hpr_lamp_tint'] = tint
        print('NOTE %s: lamp tinted %s (texture %s, glow colour of channel %s)' % (target_name, tint, d.image.name, ch))
    if lm is not None and ch:
        lm.image = H.solid_image(LAMP_CH[ch], tdir); print('NOTE %s: lightmap %s = %s' % (target_name, lm.image.name, ch))
    elif lm is not None and role != 'plate' and not ch:
        lm.image = H.lib_image('89_20_8C_6D')   # not a lamp: black lightmap, so it can never light up (lights on or off)
    elif lm is not None and lm.image is None and role == 'plate':
        lm.image = H.solid_image((0, 0.11, 0, 1), tdir, size=16, gradient=(1, 0.11, 0.29))
    new['hpr_preset'] = role
    for k in ('hpr_uvs_from_source', 'hpr_cutout'):
        if old.get(k) and k not in new.keys(): new[k] = old[k]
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
        if role == 'taillight_red':   # tail and brake are separate unless one element does both
            role = 'taillight_red:R' if re.search(r'brake|stop|third|chmsl|high_?mount', m.name, re.I) and not re.search(r'tail', m.name, re.I) else 'taillight_red:G'
        print('SUGGEST %-50s -> %s' % (m.name[:50], role))
    print('NOTE copy these into a map.json ("role", or {"role": r, "channel": "R|G|RG|B", "tint": "#RRGGBB"} for lamps), fix the "?" and wrong')
    print('     guesses (classify_lamps.py for lamp roles: tail G, brake R, both RG only if one element does both), then run: map map.json')
    sys.exit(0)

done = 0
if pos[0] == 'map':
    mp = json.load(open(pos[1], encoding='utf-8'))
    for mat, v in mp.items():
        role, ch, tn = (v, None, None) if isinstance(v, str) else (v['role'], v.get('channel'), v.get('tint'))
        if isinstance(v, str) and ':' in v: role, ch = v.split(':', 1)
        done += apply(mat, role, ch, tn)
else:
    for mat in pos[1:]:
        done += apply(mat, pos[0], flags.get('--channel') if isinstance(flags.get('--channel'), str) else None, flags.get('--tint') if isinstance(flags.get('--tint'), str) else None)

for m in [m for m in bpy.data.materials if m.name.startswith('HPR_') and m.use_fake_user and m.users <= 1]:
    bpy.data.materials.remove(m)   # drop unused library templates (never a real material)
if done: H.save(flags)
if done and '--save' not in flags: print('NOTE not saved (add --save)')
