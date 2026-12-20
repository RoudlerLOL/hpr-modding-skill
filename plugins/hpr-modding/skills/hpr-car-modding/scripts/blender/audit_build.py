"""THE GATE: a build is not done until this prints AUDIT PASS. Read-only.
Usage: blender -b <build.blend> --python audit_build.py -- --reference <ref_slot.blend> [--tyres stock|own] [--plate yes|no]
Fails (FAIL lines) on every fault seen in real test builds:
 - meshes outside the HPR collections (floating leftovers), materials without an HPR shader
 - materials not made by apply_preset.py (hand-written values instead of the Huracan/Chiron/stock values)
 - a NORMAL MAP in a colour slot (lavender seats), an RGB normal map in an HPR normal slot, empty colour slots,
   lit lamps without a lightmap, missing / non-power-of-two / byte-reversed library textures
 - streaky shading on the paint (custom normals broken), paint tinted by vertex colour
 - no tyres, or tyres not centred on / sized to the rims; tyre layout different from the stock tyre
 - source licence plate left in, no plate, plate floating off the body
 - mirror glass without the mirror values
 - steering bone off the wheel centre, driver far from the measured seat offsets
 - more entries per type than the stock car, Model slot/LOD layouts different from the stock car
Exit code 1 if anything FAILs."""
import bpy, bmesh, os, sys, math, runpy, io, contextlib
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
saved_argv = sys.argv[:]
TYRES = flags.get('--tyres', 'stock'); PLATE = flags.get('--plate', 'yes')
fails, warns = [], []
def FAIL(msg): fails.append(msg); print('FAIL', msg)
def WARN(msg): warns.append(msg); print('WARN', msg)
def OK(msg): print('OK  ', msg)

veh = H.veh_collection()
if veh is None: FAIL('no VEH_<slot>_MS collection: the HPR structure is missing'); print('AUDIT FAIL'); sys.exit(1)
meshes = H.collection_meshes(veh); mset = set(meshes)

# ---------------------------------------------------------------- leftovers / shaders / presets
stray = [o.name for o in bpy.data.objects if o.type == 'MESH' and o not in mset and o.visible_get()]
(FAIL if stray else OK)('meshes outside the HPR collections: %s' % (stray[:10] or 'none'))
used = {s.material for o in meshes for s in o.material_slots if s.material}
noshader = [m.name for m in used if not m.get('shader_type')]
(FAIL if noshader else OK)('materials without an HPR shader: %s' % (noshader[:10] or 'none'))
wheel_meshes = set(H.collection_meshes(H.sub('_Wheels')))
stock_wheel = {s.material for o in wheel_meshes for s in o.material_slots if s.material and s.material.get('shader_type') == 'Vehicle_Tyre'}
untagged = [m.name for m in used if m.get('shader_type') and not m.get('hpr_preset') and m not in stock_wheel]
(FAIL if untagged else OK)('materials not made by apply_preset.py (no Huracan/Chiron/stock values): %s' % (untagged[:12] or 'none'))

# ---------------------------------------------------------------- exporter: every resource needs a hex ID name
def hexok(n): return bool(H.HEX.match(n.split('.')[0]))
bad = sorted({m.name for m in used if not hexok(m.name)} |
             {n.image.name for m in used if m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and not n.image.get('is_shared_asset') and not hexok(n.image.name)} |
             {o.name for o in meshes if not hexok(o.name)} |
             {o.name for o in bpy.data.objects if o.type == 'EMPTY' and ('object_index' in o) and not hexok(o.name)})
(FAIL if bad else OK)('resource names the exporter rejects ("ResourceId is not a valid hexadecimal string"): %s' % (bad[:12] or 'none'))

# ---------------------------------------------------------------- textures
for m in used:
    if not m.node_tree: continue
    st = m.get('shader_type') or ''
    for n in m.node_tree.nodes:
        if n.type != 'TEX_IMAGE': continue
        im = n.image
        if n.name in H.COLOUR_SLOTS:
            if im is None and 'Glass' not in st: FAIL('%s: colour slot %s is EMPTY (part goes untextured in game)' % (m.name, n.name))
            elif im is not None and not im.get('is_shared_asset') and H.is_normal_map(im, m): FAIL('%s: NORMAL MAP %s used as colour in %s' % (m.name, im.name, n.name))
        if n.name in H.NORMAL_SLOTS and im is not None and not im.get('is_shared_asset') and not H.is_hpr_normal(im):
            FAIL('%s: %s holds an RGB normal map %s (HPR wants X in alpha, Y in green): leave it empty or convert it' % (m.name, n.name, im.name))
        if n.name in H.COLOUR_SLOTS and im is not None and im.get('is_shared_asset') and m.get('hpr_preset') not in ('plate', 'plate_stock')                 and not im.name.startswith(H.PLATE_TEX) and m.get('shader_type') != 'Vehicle_Tyre':
            FAIL('%s: colour slot holds the game-library texture %s%s - a car part needs its own texture' % (m.name, im.name, ' (a BLACK lightmap: renders black)' if H.is_black_texture(im) else ''))
        if n.name in H.AO_SLOTS and im is not None and H.is_black_texture(im):
            FAIL('%s: AO slot holds BLACK texture %s -> the part renders BLACK in game (use the white AO %s)' % (m.name, im.name, H.WHITE_AO))
        if n.name == 'LightmapLightsTextureSampler' and im is None and m.get('hpr_lamp_channel'):
            FAIL('%s: lit lamp without a lightmap' % m.name)
        if im is None: continue
        if im.get('is_shared_asset'):
            base = im.name.split('.')[0]
            if not os.path.exists(H.lib_path(base)):
                rev = '_'.join(reversed(base.split('_')))
                FAIL('%s: library texture %s not found%s' % (m.name, base, ' (byte-REVERSED: run post_id_fix.py)' if os.path.exists(H.lib_path(rev)) else ''))
        else:
            w, h = im.size
            if not w or not h: FAIL('%s: texture %s has no pixels (missing file)' % (m.name, im.name))
            elif w & (w - 1) or h & (h - 1) or w < 4 or h < 4: FAIL('%s: texture %s is %dx%d, not power-of-two (run prepare_textures.py)' % (m.name, im.name, w, h))
            if '.' in im.name: FAIL('texture name %s has a .00x suffix' % im.name)
OK('texture checks done')

# ---------------------------------------------------------------- skinning (damage + moving parts)
for o in H.collection_meshes(H.sub('_Graphics')):
    if not o.vertex_groups:
        FAIL('%s has NO skinning (no vertex groups): no damage deformation, steering wheel/wing cannot move. Weight it to the stock bones' % o.name); continue
    unw = sum(1 for v in o.data.vertices if not any(g.weight > 0 for g in v.groups))
    (FAIL if unw > 0.01 * len(o.data.vertices) else OK)('%s skinning: %d of %d verts unweighted' % (o.name, unw, len(o.data.vertices)))

# ---------------------------------------------------------------- UV2 (AO / lightmap layout)
import numpy as _np
for o in H.collection_meshes(H.sub('_Graphics')):
    u1, u2 = o.data.uv_layers.get('UVMap'), o.data.uv_layers.get('UV2Map')
    if u2 is None: FAIL('%s: no UV2Map (AO/lightmap layout)' % o.name); continue
    a = _np.empty(len(u2.data) * 2); u2.data.foreach_get('uv', a)
    if len(a) and (a.min() < -0.5 or a.max() > 1.5):
        WARN('%s: UV2Map spans %.1f..%.1f (stock cars keep it in 0..1). Fine with the 4x4 AO/lightmaps of the presets, wrong with a baked AO' % (o.name, a.min(), a.max()))

# ---------------------------------------------------------------- textured parts must keep their UVs (collapsed UVs = texture "gone")
import numpy as _np2
for o in H.collection_meshes(H.sub('_Graphics')):
    uvl = o.data.uv_layers.get('UVMap')
    if uvl is None or o.get('renderable_index', 0) != 0: continue
    a = _np2.empty(len(uvl.data) * 2); uvl.data.foreach_get('uv', a); a = a.reshape(-1, 2)
    mi = _np2.empty(len(o.data.polygons), dtype=_np2.int32); o.data.polygons.foreach_get('material_index', mi)
    ls = _np2.empty(len(o.data.polygons), dtype=_np2.int32); o.data.polygons.foreach_get('loop_start', ls)
    lt = _np2.empty(len(o.data.polygons), dtype=_np2.int32); o.data.polygons.foreach_get('loop_total', lt)
    for i, s in enumerate(o.material_slots):
        m = s.material
        if not m or not (m.get('hpr_lamp_channel') or m.get('hpr_preset') in ('unlit_lamp', 'taillight_red', 'headlight_lens', 'badge', 'textured_trim', 'interior')): continue
        sel = _np2.where(mi == i)[0]
        if len(sel) < 20: continue
        idx = _np2.concatenate([_np2.arange(ls[k], ls[k] + lt[k]) for k in sel[:4000]])
        span = (a[idx].max(0) - a[idx].min(0)).max()
        if span < 0.06:   # a one-colour texture looks the same wherever the UVs sit: nothing is lost
            dd = m.node_tree.nodes.get('DiffuseTextureSampler') if m.node_tree else None
            if dd is not None and dd.image is not None and dd.image.size[0] > 0:
                _px = _np2.empty(dd.image.size[0] * dd.image.size[1] * 4, dtype=_np2.float32); dd.image.pixels.foreach_get(_px)
                if _px.reshape(-1, 4)[:, :3].std(0).max() < 0.02: continue
        if span < 0.06 and m.get('hpr_uvs_from_source'): OK('%s on %s: UVs in a small area (%.3f) but they ARE the UVs of the source model (restore_uvs.py)' % (m.name, o.name, span)); continue
        if span < 0.06: FAIL('%s on %s: %d faces with their UVs collapsed into %.3f of the texture -> the texture shows as one flat colour (restore_uvs.py <source>)' % (m.name, o.name, len(sel), span))

# ---------------------------------------------------------------- nothing glows unless it is a lamp; no palette-tinted shaders
for m in used:
    st = m.get('shader_type') or ''
    add = list(m.get('mEmissiveAdditiveAmount', [0]))[0] if m.get('mEmissiveAdditiveAmount') is not None else 0
    if add > 0: FAIL('%s: mEmissiveAdditiveAmount %.2f makes it glow ALWAYS (lights off too): must be 0' % (m.name, add))
    if 'ColourOverride' in st and m.get('materialDiffuse') is None:
        FAIL('%s: ColourOverride shader without materialDiffuse (its override colour) -> takes the palette colour: use apply_preset.py carbon/textured_trim' % m.name)
    lm = m.node_tree.nodes.get('LightmapLightsTextureSampler') if m.node_tree else None
    if lm is not None and lm.image is not None and not m.get('hpr_lamp_channel') and m.get('hpr_preset') not in ('plate', 'plate_stock')             and not H.is_black_texture(lm.image) and 'Paint' not in st:
        FAIL('%s: not a lamp but its lightmap %s is lit -> it glows with the lights (or looks lit when off): black lightmap' % (m.name, lm.image.name))

# ---------------------------------------------------------------- lamp glass never glows; the plate lights up
for m in used:
    st = m.get('shader_type') or ''
    if 'Glass' in st:
        gc = list(m.get('mGlassColour', [0, 0, 0]))[:3]; si = list(m.get('mSelfIlluminationMultiplier', [0]))[0]
        red = m.get('hpr_preset') == 'red_tail_glass' or (gc[0] > 0.1 and gc[0] > 3 * max(gc[1], gc[2], 1e-4))
        if red and si > 0: FAIL('%s: red tail glass GLOWS (self-illumination %.1f): it must be 0 (red_tail_glass preset)' % (m.name, si))
for m in used:
    if m.get('hpr_lamp_channel') == 'RG': WARN('%s: tail AND brake on one element (RG) - fine only if the model really uses one part for both; else tail G / brake R' % m.name)
for m in used:   # tail / brake lamps must be red themselves
    ch = m.get('hpr_lamp_channel')
    if m.node_tree and (m.get('hpr_preset') == 'taillight_red' or ch in ('R', 'RG')):
        d = m.node_tree.nodes.get('DiffuseTextureSampler')
        if d is not None and d.image is not None and not H.is_red_texture(d.image) and not m.get('hpr_lamp_tint'):
            FAIL('%s: tail/brake lamp texture %s is not red -> WHITE when off, PINK when lit (apply_preset.py taillight_red makes a red copy)' % (m.name, d.image.name))
plate_mats = {m for m in used if m.get('hpr_preset') in ('plate', 'plate_stock') or (m.node_tree and any(n.type == 'TEX_IMAGE' and n.name == 'DiffuseTextureSampler' and n.image and n.image.name.startswith(H.PLATE_TEX) for n in m.node_tree.nodes))}
for m in plate_mats:
    lm = m.node_tree.nodes.get('LightmapLightsTextureSampler') if m.node_tree else None
    st = H.image_stats(lm.image) if lm is not None and lm.image is not None else None
    (OK if st and st[1] > 0.05 else FAIL)('plate %s: lightmap %s%s' % (m.name, (lm.image.name if lm is not None and lm.image else 'NONE'), '' if st and st[1] > 0.05 else ' -> the plate will NOT light up with the headlights (needs green: make_plate.py)'))

# ---------------------------------------------------------------- interior materials only inside the cabin
_bb = [o.matrix_world @ Vector(c) for o in H.collection_meshes(H.sub('_Graphics')) for c in o.bound_box]
if _bb:
    _lo = [min(p[i] for p in _bb) for i in range(3)]; _hi = [max(p[i] for p in _bb) for i in range(3)]
    for m in used:
        if m.get('hpr_preset') != 'interior': continue
        cs = [o.matrix_world @ p.center for o in H.collection_meshes(H.sub('_Graphics')) for i, s in enumerate(o.material_slots) if s.material == m
              for p in o.data.polygons if p.material_index == i]
        if not cs: continue
        out = sum(1 for c in cs if abs(c.x) > 0.85 * _hi[0] or c.z < _lo[2] + 0.2 * (_hi[2] - _lo[2]) or c.y < _lo[1] + 0.15 * (_hi[1] - _lo[1]) or c.y > _hi[1] - 0.15 * (_hi[1] - _lo[1])) / len(cs)
        if out > 0.35: FAIL('%s: interior preset but %.0f%% of its faces are on the OUTSIDE of the car -> exterior carbon/plastic: apply_preset.py carbon|textured_trim|trim_1bit %s' % (m.name, out * 100, m.name))

# ---------------------------------------------------------------- no NULL BLACK colour textures (pure 0 = a flat hole in game)
for m in used:
    if not m.node_tree or 'Glass' in str(m.get('shader_type', '')): continue
    d = m.node_tree.nodes.get('DiffuseTextureSampler'); im = d.image if d is not None else None
    if im is None: continue
    st = H.image_stats(im)
    if st and H.luminance(st[:3]) < 0.004:
        FAIL('%s: colour texture %s is NULL BLACK (mean %.4f) -> renders as a flat black hole in game: apply_preset.py <role> %s (lifts it to the black floor)' % (m.name, im.name, H.luminance(st[:3]), m.name))

# ---------------------------------------------------------------- badges / decals must be cut-outs, not squares
for m in used:
    if not (m.get('hpr_preset') in ('badge', 'wheel_decal') or m.get('hpr_cutout')) or not m.node_tree: continue   # grilles on trim_1bit may be solid
    d = m.node_tree.nodes.get('DiffuseTextureSampler'); im = d.image if d is not None else None
    if im is None or im.get('is_shared_asset'): continue
    if m.get('hpr_badge_solid'): OK('%s: solid badge plate (its lettering is in the texture/normal, a cut-out would delete it - make_badges.py)' % m.name); continue
    st = H.image_stats(im)
    import numpy as _n
    a = _n.empty(im.size[0] * im.size[1] * 4, dtype=_n.float32); im.pixels.foreach_get(a); clear = (a[3::4] < 0.5).mean()
    (FAIL if clear < 0.05 else OK)('%s (%s): %.0f%% of the texture is transparent%s' % (m.name, m.get('hpr_preset'), clear * 100, ' -> renders as a SOLID RECTANGLE: run make_badges.py' if clear < 0.05 else ''))

# ---------------------------------------------------------------- body panels on the chrome-like badge shader (Charger EV rear bumper)
_panel = [(o.name, m.name, a) for m in used if m.get('hpr_preset') == 'badge' for o in meshes if o not in wheel_meshes for _, a in H.badge_panels(o, m)]
for _o, _m, _a in _panel: FAIL('%s: %.2f m2 of body panel on the badge material %s -> mirror-shiny instead of gloss black: split_badge_panels.py' % (_o, _a, _m))
if not _panel: OK('no body panel on a badge material')

# ---------------------------------------------------------------- cabin glass: dark, not a mirror
for m in used:
    if m.get('hpr_preset') == 'windscreen' and list(m.get('mGlassControls', [0, 1]))[1] > 0.4:
        FAIL('%s: cabin glass reflection cap %.2f (> 0.4, the highest on stock windows) -> mirror-like windows: apply_preset.py windscreen %s' % (m.name, m['mGlassControls'][1], m.name))

# ---------------------------------------------------------------- paint shading + vertex colour
for o in H.collection_meshes(H.sub('_Graphics')):
    paint = {i for i, s in enumerate(o.material_slots) if s.material and 'PaintGloss' in (s.material.get('shader_type') or '')}
    if not paint: continue
    me = o.data; me.calc_normals_split(); dv = []
    for p in me.polygons:
        if p.material_index in paint:
            for li in p.loop_indices: dv.append(math.degrees(p.normal.angle(me.loops[li].normal, 0)))
    dv.sort(); p95 = dv[int(len(dv) * .95)] if dv else 0
    if o.get('renderable_index', 0) == 0:
        (OK if me.has_custom_normals else FAIL)('%s paint shading: %s custom normals (p95 %.0f deg)%s' % (o.name, 'has' if me.has_custom_normals else 'NO', p95, '' if me.has_custom_normals else ' -> streaky paint: run transfer_normals.py'))
    vc = me.color_attributes.get('VColor1')
    if vc and vc.domain == 'CORNER':
        cols = [vc.data[li].color for p in me.polygons if p.material_index in paint for li in p.loop_indices[:1]]
        dark = sum(1 for c in cols if min(c[:3]) < 0.9) / max(1, len(cols))
        (FAIL if dark > 0.05 else OK)('%s paint VColor1: %.0f%% of paint faces tinted (must be white)' % (o.name, dark * 100))

# ---------------------------------------------------------------- reference (stock car)
REF = None
if isinstance(flags.get('--reference'), str):
    REF = H.load_reference(flags['--reference'])
else:
    WARN('no --reference: stock comparisons skipped (tyre layout, plate, counts, layouts, driver)')

# ---------------------------------------------------------------- tyres and rims
is_tyre = lambda o: any(s.material and s.material.get('shader_type') == 'Vehicle_Tyre' for s in o.material_slots)
wc = H.sub('_Wheels')
corners = {}
for e in [o for o in (wc.objects if wc else []) if o.type == 'EMPTY' and 'placement' in o]: corners.setdefault(e['placement'], []).append(e)
if len(corners) < 4: FAIL('wheels: only %d corners with wheel empties' % len(corners))
for pl, es in sorted(corners.items()):
    tyres = [c for e in es for c in e.children if c.type == 'MESH' and is_tyre(c)]
    if not tyres: FAIL('%s: NO TYRE (stock tyres: fit_stock_tyres.py)' % pl); continue
    te = tyres[0].parent
    rims = [c for e in es if e is not te and e.get('spinnable', True) for c in e.children if c.type == 'MESH' and not is_tyre(c)]
    if not rims: FAIL('%s: no rim' % pl); continue
    inv = te.matrix_world.inverted()
    def P(o): return [inv @ o.matrix_world @ v.co for v in o.data.vertices]
    lod0 = min(tyres, key=lambda t: t.get('renderable_index', 0)); tp = P(lod0)
    rim = max(rims, key=lambda r: (lambda p: max(q.y for q in p) - min(q.y for q in p))(P(r))); rp = P(rim)
    cen = lambda p: Vector(((min(q.y for q in p) + max(q.y for q in p)) / 2, (min(q.z for q in p) + max(q.z for q in p)) / 2))
    tc, rc = cen(tp), cen(rp)
    t_in = min(math.hypot(q.y - tc.x, q.z - tc.y) for q in tp); r_out = max(math.hypot(q.y - rc.x, q.z - rc.y) for q in rp)
    off = (tc - rc).length * 1000; gap = (r_out - t_in) * 1000
    (FAIL if off > 3 else OK)('%s: tyre centre %.1f mm from the rim centre' % (pl, off))
    (FAIL if not (2 <= gap <= 25) else OK)('%s: tyre bead %.1f mm under the rim lip (want ~10)' % (pl, gap))
    if REF:   # the tyre must stand on the stock ground (stock wheel centre height - stock tyre radius)
        rts = [o for o in REF.objects if o.type == 'MESH' and o.parent and o.parent.get('placement') == pl and is_tyre(o) and o.get('renderable_index', 0) == 0]
        if rts:
            rt = rts[0]; ground = min((rt.matrix_world @ v.co).z for v in rt.data.vertices)
            low = min((lod0.matrix_world @ v.co).z for v in lod0.data.vertices)
            dz = (low - ground) * 1000
            (FAIL if abs(dz) > 5 else OK)('%s: tyre bottom %+.0f mm from the stock ground%s' % (pl, dz, ' (SINKS into the road)' if dz < -5 else ' (FLOATS)' if dz > 5 else ''))
    if REF and TYRES == 'stock':
        rt = [o for o in REF.objects if o and o.type == 'MESH' and o.parent and o.parent.get('placement') == pl and is_tyre(o)]
        if rt and sorted(t.get('renderable_index') for t in tyres) != sorted(t.get('renderable_index') for t in rt):
            FAIL('%s: tyre LOD meshes %s differ from stock %s' % (pl, sorted(t.get('renderable_index') for t in tyres), sorted(t.get('renderable_index') for t in rt)))

# ---------------------------------------------------------------- wheel shaders
for pl, es in sorted(corners.items()):
    for e in es:
        for c in [c for c in e.children if c.type == 'MESH']:
            for s in c.material_slots:
                st = (s.material.get('shader_type') or '') if s.material else ''
                if not (st.startswith('Vehicle_Wheel') or st == 'Vehicle_Tyre'):
                    FAIL('%s: wheel part %s uses %s (wheel parts need a Vehicle_Wheel_* shader, tyres Vehicle_Tyre: rim/brake_disc/caliper/wheel_decal/tyre presets)' % (pl, c.name, st or 'NO shader'))
                elif 'Brakedisc' in st and not (s.material.node_tree.nodes.get('BlurDiffuseTextureSampler') and s.material.node_tree.nodes['BlurDiffuseTextureSampler'].image):
                    FAIL('%s: %s uses the Brakedisc shader without its own blur textures (glows white): use the brake_disc preset' % (pl, s.material.name))
OK('wheel shader checks done')

# ---------------------------------------------------------------- wheelbase + wheel empties on the wheels (physics)
if REF and len(corners) == 4:
    st = {}
    for o in REF.objects:
        if o.type == 'EMPTY' and o.get('placement'): st.setdefault(o['placement'], o.matrix_world.translation.copy())
    bw = {pl: es[0].matrix_world.translation.copy() for pl, es in corners.items()}
    if len(st) == 4:
        dev = {ax: abs(((bw[ax + 'right'] + bw[ax + 'left']) / 2).y - ((st[ax + 'right'] + st[ax + 'left']) / 2).y) * 1000 for ax in ('front', 'rear')}
        best = min(dev, key=dev.get)
        (FAIL if dev[best] > 10 else OK)('wheelbase: %s axle %.0f mm from the stock %s axle (other axle %.0f mm). One axle must sit on stock: align_to_wheelbase.py' % (best, dev[best], best, max(dev.values())))
    for pl, es in sorted(corners.items()):
        rims = [c for e in es if e.get('spinnable', True) for c in e.children if c.type == 'MESH' and not is_tyre(c)]
        if not rims: continue
        rim = max(rims, key=lambda r: r.dimensions.length)
        pts = [rim.matrix_world @ v.co for v in rim.data.vertices]
        rc = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
        e0 = es[0].matrix_world.translation
        d = Vector((0, rc.y - e0.y, rc.z - e0.z)).length * 1000
        (FAIL if d > 5 else OK)('%s: wheel empty %.1f mm from the rim centre%s' % (pl, d, ' (the physics wheel is not where the visible wheel is)' if d > 5 else ''))

# ---------------------------------------------------------------- plate
plate_faces, src_plate = [], []
for o in meshes:
    for p in o.data.polygons:
        m = o.material_slots[p.material_index].material if p.material_index < len(o.material_slots) else None
        if m is None: continue
        if m.get('hpr_preset') in ('plate', 'plate_stock') or (m.node_tree and any(n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith(H.PLATE_TEX) for n in m.node_tree.nodes)):
            plate_faces.append((o, p))
        elif H.PLATE_RX.search(m.name) and not H.NOT_PLATE_RX.search(m.name):
            src_plate.append(m.name)
(FAIL if src_plate else OK)('source plate faces left in: %s' % (sorted(set(src_plate))[:5] or 'none'))
if PLATE == 'yes':
    if not plate_faces: FAIL('no plate (make_plate.py --reference <stock>)')
    else:
        dg = bpy.context.evaluated_depsgraph_get(); gaps = []
        for o, p in [x for x in plate_faces if x[0].get('renderable_index', 0) == 0][:40]:
            c = o.matrix_world @ p.center; n = (o.matrix_world.inverted().transposed().to_3x3() @ p.normal).normalized()
            hit, loc, *_ = bpy.context.scene.ray_cast(dg, c - n * 0.0005, -n, distance=0.1)
            gaps.append((loc - c).length * 1000 if hit else 100)
        gaps.sort(); g = gaps[len(gaps) // 2] if gaps else 100
        (FAIL if g > 6 else OK)('plate: %d faces, gap to the body %.1f mm (stock cars: 1-4 mm)%s' % (len(plate_faces), g, ' FLOATING' if g > 6 else ''))
        if REF:   # literally the vanilla plate: same faces, same width
            rp = [(o, p) for o in REF.objects if o.type == 'MESH' and o.get('renderable_index', 0) == 0 and o.parent is not None and not o.parent.get('placement')
                  for p in o.data.polygons if p.material_index < len(o.material_slots) and o.material_slots[p.material_index].material
                  and o.material_slots[p.material_index].material.node_tree and any(n.type == 'TEX_IMAGE' and n.name == 'DiffuseTextureSampler' and n.image
                  and n.image.name.startswith(H.PLATE_TEX) for n in o.material_slots[p.material_index].material.node_tree.nodes) and (o.matrix_world @ p.center).y > 0]
            bp = [(o, p) for o, p in plate_faces if o.get('renderable_index', 0) == 0]
            def width(fl): xs = [(o.matrix_world @ o.data.vertices[v].co).x for o, p in fl for v in p.vertices]; return (max(xs) - min(xs)) if xs else 0
            if rp:
                ok_p = len(bp) == len(rp) and abs(width(bp) - width(rp)) < 0.01
                (OK if ok_p else FAIL)('plate: %d faces, %.0f mm wide vs the stock plate %d faces, %.0f mm%s' % (len(bp), width(bp) * 1000, len(rp), width(rp) * 1000, '' if ok_p else ' -> not the whole vanilla plate: make_plate.py --reference'))
elif plate_faces: WARN('--plate no, but %d plate faces exist' % len(plate_faces))

# ---------------------------------------------------------------- glass: every kind on its own material
buf = io.StringIO(); sys.argv = saved_argv[:saved_argv.index('--') + 1]
with contextlib.redirect_stdout(buf): runpy.run_path(os.path.join(H.HERE, 'classify_glass.py'), run_name='__main__')
sys.argv = saved_argv
for line in buf.getvalue().splitlines():
    if 'FUSED' in line: FAIL('glass ' + line.split('FUSED ')[1].replace(' -> run with --assign', '') + ' -> classify_glass.py --assign')
    elif 'no material mixes' in line: OK('glass: no material mixes windscreen / windows / lamp glass / reflectors')
    elif 'cabin glass materials:' in line:
        n = int(line.split('cabin glass materials: ')[1].split()[0])
        (FAIL if n > 1 else OK)('cabin glass on %d material(s)%s' % (n, ' -> windscreen, side, rear and front windows must be ONE material: classify_glass.py --assign' if n > 1 else ''))
    elif 'CABIN-VALUES' in line: FAIL(line.split('CABIN-VALUES ')[1] + ' -> windscreen preset (side_windows values render opaque)')

# ---------------------------------------------------------------- mirrors
buf = io.StringIO()
saved = sys.argv[:]; sys.argv = saved[:saved.index('--') + 1]
with contextlib.redirect_stdout(buf): runpy.run_path(os.path.join(H.HERE, 'find_mirrors.py'), run_name='__main__')
sys.argv = saved
for line in buf.getvalue().splitlines():
    if not line.startswith('MIRROR'): continue
    if 'NOT FOUND' in line: WARN(line[7:] + ' - check the mirrors in a render')
    elif "preset mirror" in line: OK(line[7:])
    else:
        names = line.split("material(s) ['")[1].split("']")[0].split("', '") if "material(s) ['" in line else []
        good = [n for n in names if bpy.data.materials.get(n) and bpy.data.materials[n].get('shader_type') == 'Vehicle_Opaque_Reflective'
                and list(bpy.data.materials[n].get('mReflectionControls', [0]))[:3] == [1.0, 1.0, 3.0]]
        (OK if good and len(good) == len(names) else FAIL)(line[7:] + ('' if good and len(good) == len(names) else ' -> no mirror values: run find_mirrors.py --assign'))

# ---------------------------------------------------------------- steering + driver
buf = io.StringIO(); sys.argv = saved[:saved.index('--') + 1] + ['--check'] + (['--reference', flags['--reference']] if REF else [])
try:
    with contextlib.redirect_stdout(buf): runpy.run_path(os.path.join(H.HERE, 'place_driver.py'), run_name='__main__')
except SystemExit as e:
    FAIL('steering/driver: %s' % e)
sys.argv = saved
for line in buf.getvalue().splitlines():
    if 'off by' in line:
        mm = float(line.split('off by ')[1].split(' mm')[0]); (FAIL if mm > 30 else OK)('steering bone %.0f mm from the wheel centre%s' % (mm, ' (run place_driver.py / post_id_fix.py)' if mm > 30 else ''))
    if 'DRV CHECK' in line: (WARN if 'WARN' in line else OK)('driver ' + line.split('DRV CHECK ')[1])

# ---------------------------------------------------------------- counts and layouts vs stock
if REF:
    rmats = {m.name for o in REF.objects if o and o.type == 'MESH' for s in o.material_slots if s.material for m in [s.material]}
    rtex = {i.name.split('.')[0] for i in REF.images if i and not i.get('is_shared_asset') and i.size[0]}
    btex = {n.image.name.split('.')[0] for m in used if m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and not n.image.get('is_shared_asset')}
    (FAIL if len(used) > len(rmats) else OK)('materials %d vs stock %d%s' % (len(used), len(rmats), ' -> run tidy_materials.py, then atlas small ones' if len(used) > len(rmats) else ''))
    (FAIL if len(btex) > len(rtex) else OK)('own textures %d vs stock %d (pack small ones into an atlas if over)' % (len(btex), len(rtex)))
    rg = {o.get('object_index'): (list(o.get('renderable_indices', [])), [round(x) for x in o.get('lod_distances', [])]) for o in REF.objects if o and o.type == 'EMPTY' and 'object_index' in o and not o.get('placement')}
    for e in H.graphics_parts():
        lay = (list(e.get('renderable_indices', [])), [round(x) for x in e.get('lod_distances', [])])
        if e['object_index'] in rg:
            st_ri, st_lod = rg[e['object_index']]; ri, lod = lay
            same = len(ri) == len(st_ri) and all((a == 255) == (b == 255) for a, b in zip(ri, st_ri)) and lod == st_lod
            if not same: FAIL('part %s layout %s differs from stock %s (keep the slot count, the 255 holes and the LOD distances)' % (e['object_index'], lay, (st_ri, st_lod)))
    OK('layout/count checks done')

# ---------------------------------------------------------------- never another car's own textures (only VALUES are shared)
import json as _json
_forb = set(_json.load(open(os.path.join(H.SKILL, 'references', 'materials', 'reference_textures.json'), encoding='utf-8'))['ids'])
for m in used:
    for n in (m.node_tree.nodes if m.node_tree else []):
        if n.type == 'TEX_IMAGE' and n.image is not None and n.image.name.split('.')[0] in _forb:
            FAIL('%s: %s uses %s - a texture of a REFERENCE car (Huracan/Chiron/One:1). Only their values are shared: put the own texture of the car back (apply_preset.py keeps it)' % (m.name, n.name, n.image.name))

# ---------------------------------------------------------------- no skill bookkeeping in the mod; values = the library's, never invented
if H.RAW_TAGGED:
    FAIL('%d materials carry hpr_* custom properties in the .blend (%s...) - skill bookkeeping, not part of the mod: run tidy_materials.py (moves them to the work folder, hpr_tags.json)' % (len(H.RAW_TAGGED), ', '.join(H.RAW_TAGGED[:4])))
_SKIP = {'is_shared_asset', 'SamplerStateIds', 'LightmappedLightsRedChannelColour', 'LightmappedLightsGreenChannelColour', 'LightmappedLightsBlueChannelColour'} | set(H.TAG_KEYS)
with bpy.data.libraries.load(H.MATLIB, link=False) as (_df, _dt):
    _dt.materials = [n for n in _df.materials if n.startswith('HPR_')]
_lib = {m.name[4:]: m for m in _dt.materials if m is not None}
_ovp = os.path.join(os.path.dirname(bpy.data.filepath), 'work', 'overrides.json')
_ov = _json.load(open(_ovp, encoding='utf-8')) if os.path.exists(_ovp) else {}   # {"<material>": {"<prop>": {"value": [...], "reason": "...", "source": "..."}}}
for _mn, _props in _ov.items():
    for _k, _v in _props.items(): print('NOTE override %s.%s = %s (%s; %s)' % (_mn, _k, _v.get('value'), _v.get('reason', 'NO REASON'), _v.get('source', '?')))
for m in used:
    role = m.get('hpr_preset'); L = _lib.get(role)
    if L is None: continue
    if m.get('shader_type') != L.get('shader_type'):
        FAIL('%s: preset %s but shader %s (library: %s) -> apply_preset.py %s %s' % (m.name, role, m.get('shader_type'), L.get('shader_type'), role, m.name)); continue
    bad = []
    for k in L.keys():
        if k in _SKIP or k.startswith('_'): continue
        if k in _ov.get(m.name, {}) and _ov[m.name][k].get('reason'): continue   # a deliberate, recorded override
        a, b = L[k], m.get(k)
        try: same = b is not None and len(a) == len(b) and all(abs(x - y) < 1e-3 for x, y in zip(a, b))
        except TypeError: same = a == b
        if not same: bad.append('%s %s (library %s)' % (k, 'MISSING' if b is None else [round(x, 4) for x in b] if hasattr(b, '__len__') else b, [round(x, 4) for x in a] if hasattr(a, '__len__') else a))
    if bad: FAIL('%s (%s): values differ from the %s library material: %s -> never hand-set values: apply_preset.py %s %s' % (m.name, role, L.get('hpr_preset_source', role), '; '.join(bad[:3]), role, m.name))
for _m in _dt.materials:
    if _m is not None: bpy.data.materials.remove(_m)

# ---------------------------------------------------------------- exporter UV layers: exact names only (else zeroed UVs in game)
_KEEP = ('UVMap', 'UV2Map', 'UV3Map', 'UV6Map')
for o in H.collection_meshes(H.veh_collection()):
    extra = [n for n in o.data.uv_layers.keys() if n not in _KEEP]
    if extra: FAIL('%s: UV layers %s - the exporter only knows %s; any other name zeroes the UV channels in game: fix_uv_layers.py' % (o.name, extra, ', '.join(_KEEP)))
    if o.data.uv_layers and any(n not in o.data.uv_layers for n in ('UV3Map', 'UV6Map')) and any('Livery' in str(s.material.get('shader_type', '')) or 'Wrap' in str(s.material.get('shader_type', '')) for s in o.material_slots if s.material):
        FAIL('%s: livery/wrap shader but no UV3Map/UV6Map (the livery samples them): fix_uv_layers.py' % o.name)

# ---------------------------------------------------------------- one UV per vertex in the export: clashing faces = scrambled texture in game
for _me in {o.data for o in meshes}:
    _c = H.uv_clashes(_me)
    if _c: FAIL('%s: vertices whose faces disagree on their UVs %s - fine in Blender, scrambled in game (the exporter keeps one UV per vertex): unify_uv_tiles.py' % (_me.name, _c))

# ---------------------------------------------------------------- tyre blur normal must be its own image
for m in used:
    if 'Tyre' not in str(m.get('shader_type', '')) or not m.node_tree: continue
    a, b = m.node_tree.nodes.get('NormalTextureSampler'), m.node_tree.nodes.get('BlurNormalTextureSampler')
    if a is not None and b is not None and a.image is not None and a.image == b.image and not a.image.get('is_shared_asset'):
        FAIL('%s: blur normal is the SAME image as the normal (%s) -> give the blur its own copy (make_tyre_blur.py)' % (m.name, a.image.name))

# ---------------------------------------------------------------- invalid all-zero normal maps (GTE tyres: converted normal was 0,0,0)
_seen = set()
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        im = getattr(n, 'image', None)
        if im is None or 'Normal' not in n.name or im.name in _seen or im.get('is_shared_asset') or not im.has_data and not im.filepath: continue
        _seen.add(im.name)
        try:
            import numpy as _np
            px = _np.empty(len(im.pixels), _np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)[:, :3]
            if px.size and px.max() < 0.02:
                FAIL('%s: normal map %s is all (0,0,0) - invalid; use the shared neutral normal E7_A5_A4_93' % (m.name, im.name))
        except Exception: pass

# ---------------------------------------------------------------- mirrored right wheels must have the left wheels' winding
for _r, _l in H.wheel_winding_mismatches():
    FAIL('%s: right wheel mesh wound opposite to its left twin %s -> shows its INSIDE in game: fix_wheel_winding.py' % (_r.name, _l.name))

# ---------------------------------------------------------------- '.001' twins the exporter would merge (left tyre mapping lost)
for _k, _d, _t in H.shared_id_conflicts():
    (FAIL if _t else WARN)('%s exports as %s (name cut at the dot) but its local mesh/UVs differ -> the game shows the mesh and mapping of %s there%s' % (
        _d.name, _k.name.split('.')[0], _k.name, ': split_shared_ids.py (tyre lettering)' if _t else ' (fine if it looks symmetric; else split_shared_ids.py)'))

from export_corners import check_export_corners
check_export_corners(H.collection_meshes(H.sub('_Graphics')) + list(wheel_meshes), FAIL, OK)
print('AUDIT %s: %d fail, %d warn' % ('PASS' if not fails else 'FAIL', len(fails), len(warns)))
sys.exit(1 if fails else 0)
