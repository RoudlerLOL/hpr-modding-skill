"""Badges, lettering and decals that render as their SHAPE, not as squares (in place). Run BEFORE apply_preset on those materials.
Usage: blender -b <build.blend> --python make_badges.py -- [<material> ...] [--threshold 0.08] [--save]
Without names: every material named like a badge/logo/emblem/lettering/wordmark/decal.
A badge turns into a rectangle when its texture has no transparency or sits on a shader that ignores it. For each material:
1. Builds the cut-out: alpha from the source material's Alpha link (texture or channel), else the texture's own alpha
   (if it has transparent pixels), else from brightness against a dark background (logos on black). Writes a new hex-ID PNG
   (colour + alpha) in textures\\build.
2. Picks the shader: greyscale/chrome/white lettering -> 'badge' (Greyscale badge shader, alpha = brightness);
   coloured logos -> 'trim_1bit' (1-bit cut-out keeps the colours). Applies that preset with the new texture.
Prints BADGE lines with the transparent share of each texture (must be > 5 %)."""
import bpy, os, sys, re, colorsys, runpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
TH = float(flags['--threshold']) if isinstance(flags.get('--threshold'), str) else 0.08
RX = re.compile(r'badge|logo|emblem|letter|wordmark|decal|script|crest', re.I)
used = {s.material for o in (H.collection_meshes(H.veh_collection()) or [o for o in bpy.data.objects if o.type == 'MESH']) for s in o.material_slots if s.material}
mats = [bpy.data.materials[n] for n in pos] if pos else sorted([m for m in used if RX.search(m.name) and not m.get('hpr_preset')], key=lambda m: m.name)
tdir = H.texture_dir(flags); done = kept_solid = 0
# body panels sharing the badge material (Charger EV: the whole rear bumper) must NOT get the chrome-like badge shader
panels = 0
for m in mats:
    if m.get('hpr_preset'): continue   # finished builds: split_badge_panels.py
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        for faces, area in H.badge_panels(o, m):
            pn = 'BodyPanel_trim_%d' % panels; c = m.copy(); c.name = pn; o.data.materials.append(c); mi = len(o.data.materials) - 1
            for f in faces: o.data.polygons[f].material_index = mi
            panels += 1; print('PANEL %s: %d faces, %.2f m2 on badge material %s are a BODY PANEL -> own material %s: put it in map.json as "gloss_black"' % (o.name, len(faces), area, m.name, pn))

def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)

def alpha_source(m):
    """(image, channel) wired into the Principled Alpha, if any."""
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
    if b is None or not b.inputs['Alpha'].is_linked: return None
    l = b.inputs['Alpha'].links[0]; n = l.from_node
    if n.type == 'TEX_IMAGE' and n.image: return (n.image, 3 if l.from_socket.name == 'Alpha' else -1)
    if n.type in ('SEPRGB', 'SEPARATE_COLOR', 'SEPARATE_RGB') and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'TEX_IMAGE':
        return (n.inputs[0].links[0].from_node.image, {'R': 0, 'G': 1, 'B': 2, 'Red': 0, 'Green': 1, 'Blue': 2}.get(l.from_socket.name, 0))
    return None

for m in mats:
    if not m.node_tree: continue
    mname = m.name   # apply_preset replaces the material object (same name): keep the name, not the reference
    col = H.base_image(m)
    if col is None: print('ERR %s: no badge texture found' % m.name); continue
    if H.is_normal_map(col, m): print('GUARD %s: %s is a normal map, not the badge texture' % (m.name, col.name)); continue
    c = pixels(col); h, w = c.shape[:2]
    src = alpha_source(m); how = ''
    if src:
        ai, ch = src; a = pixels(ai) if (ai.size[0], ai.size[1]) == (w, h) else None
        if a is not None:
            cand = a[..., 3] if ch == 3 else (a[..., :3].mean(-1) if ch < 0 else a[..., ch])
            if (cand < 0.5).mean() > 0.05: alpha = cand; how = 'alpha link %s' % ai.name   # an all-opaque alpha link says nothing
    if not how and (c[..., 3] < 0.5).mean() > 0.05:
        alpha = c[..., 3]; how = 'texture alpha'
    if not how:
        lum = c[..., :3].max(-1); bg = np.median(np.concatenate([lum[0], lum[-1], lum[:, 0], lum[:, -1]]))
        alpha = np.clip((np.abs(lum - bg) - TH) / max(1e-3, 0.25 - TH), 0, 1); how = 'brightness vs background %.2f' % bg
    # what the badge's OWN faces would keep: if the cut-out clears almost all of them, the badge is a shaped plate with its
    # lettering dark-on-dark / in the normal map (e.g. a side 'Z06' plate) - cutting it out DELETES the badge. Keep it solid.
    uvs = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.uv_layers.get('UVMap'): continue
        si = {i for i, s in enumerate(o.material_slots) if s.material == m}
        if not si: continue
        uvl = o.data.uv_layers['UVMap']
        for p in o.data.polygons:
            if p.material_index in si: uvs += [uvl.data[li].uv[:] for li in p.loop_indices] + [tuple(sum(uvl.data[li].uv[k] for li in p.loop_indices) / p.loop_total for k in (0, 1))]
    if uvs:
        uv = np.array(uvs); px = np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int); py = np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int)
        kept = (alpha[py, px] > 0.5).mean()
        if kept < 0.2 and how.startswith('brightness'):
            m['hpr_badge_solid'] = 1; kept_solid += 1
            print('KEEP %s: a cut-out would clear %.0f%% of the own faces of the badge (lettering is dark-on-dark / in the normal map) -> kept SOLID, tagged hpr_badge_solid' % (m.name, (1 - kept) * 100))
            continue
    out = c.copy(); out[..., 3] = alpha
    opaque = alpha > 0.5
    sat = np.array([colorsys.rgb_to_hsv(*px[:3])[1] for px in c[opaque][:: max(1, opaque.sum() // 2000)]]) if opaque.any() else np.array([0])
    vis = c[opaque][:: max(1, opaque.sum() // 4000)] if opaque.any() else c[:1]
    hsv = np.array([colorsys.rgb_to_hsv(*px[:3]) for px in vis])
    coloured = ((hsv[:, 1] > 0.4) & (hsv[:, 2] > 0.15)).mean()   # gold/red/blue logo parts: > 5 % clearly coloured pixels = keep colour
    role = 'trim_1bit' if coloured > 0.05 or sat.mean() > 0.25 else 'badge'
    im = bpy.data.images.new(H.new_hex_id(), w, h, alpha=True); im.pixels.foreach_set(out.astype(np.float32).ravel()); im['is_shared_asset'] = False
    H.save_png(im, tdir)
    # wire the cut-out as the material's colour so apply_preset keeps it
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    d = nt.nodes.get('DiffuseTextureSampler')
    if d is not None and d.type == 'TEX_IMAGE': d.image = im
    elif b is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], b.inputs['Base Color'])
    clear = (alpha < 0.5).mean() * 100
    print('BADGE %s: cut-out %s (%s), %.0f%% transparent, %s -> %s preset' % (m.name, im.name, how, clear, 'coloured' if role == 'trim_1bit' else 'greyscale', role))
    if clear < 5: print('WARN %s: only %.0f%% transparent - check the badge in a render (it may still look like a plate)' % (m.name, clear))
    sys.argv = sys.argv[:sys.argv.index('--') + 1] + [role, mname]
    runpy.run_path(os.path.join(H.HERE, 'apply_preset.py'), run_name='__main__')
    if mname in bpy.data.materials: bpy.data.materials[mname]['hpr_cutout'] = True
    done += 1
print('BADGE done: %d' % done)
if done or kept_solid or panels: H.save(flags)
