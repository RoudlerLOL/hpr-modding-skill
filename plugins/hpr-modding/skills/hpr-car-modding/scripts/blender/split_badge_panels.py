"""Body panels that share the BADGE material/atlas -> gloss black trim (in place). Badges stay badges.
Usage: blender -b <build.blend> --python split_badge_panels.py -- [--into <gloss_black material>] [--min-area 0.05] [--save]
Why: game rips put plain body panels on the badge material (Charger EV: the whole 1.3 m2 rear bumper was in 'Badge_Geo'). The
badge preset is a chrome-like greyscale reflective shader (specular power 500), so the bumper came out mirror-shiny instead of gloss black.
- a connected piece (joined by position) above --min-area m2 is a panel, never a badge (real badges are < 0.02 m2)
- it goes to the car's existing 'gloss_black' material (sharp reflection, near-black base): no new resource.
  Its UVMap/UV3Map/UV6Map are fitted into an even patch of that texture closest to the panel's own colour (black floor applied);
  UV2Map (AO) is kept. Without a gloss_black material a new one is made with apply_preset.py.
Prints PANEL lines. make_badges.py handles the same case on source materials; audit_build.py fails on any panel left."""
import bpy, os, sys, runpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
AREA = float(flags['--min-area']) if isinstance(flags.get('--min-area'), str) else H.PANEL_AREA
meshes = H.collection_meshes(H.veh_collection())
wheel = set(H.collection_meshes(H.sub('_Wheels')))
used = {s.material for o in meshes for s in o.material_slots if s.material}
badges = [m for m in used if m.get('hpr_preset') == 'badge']

def pixels(im):
    a = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)

def even_patch(im, want):
    """(u0, v0, u1, v1) of the most fitting even patch: closest to the wanted colour, flat, with a margin against mip bleeding."""
    P = pixels(im)[..., :3]; h, w = P.shape[:2]; n = max(4, min(h, w) // 16); best = None
    for y in range(0, h - n + 1, max(1, n // 2)):
        for x in range(0, w - n + 1, max(1, n // 2)):
            b = P[y:y + n, x:x + n].reshape(-1, 3); score = np.abs(b.mean(0) - want).max() + 4 * b.std(0).max()
            if best is None or score < best[0]: best = (score, x, y, b.mean(0))
    s, x, y, c = best; q = n / 4
    return ((x + q) / w, (y + q) / h, (x + n - q) / w, (y + n - q) / h), c, s

done = 0
for m in badges:
    for o in meshes:
        if o in wheel: continue
        for faces, area in H.badge_panels(o, m, AREA):
            me = o.data; uv = me.uv_layers['UVMap']
            src = m.node_tree.nodes['DiffuseTextureSampler'].image; P = pixels(src); h, w = P.shape[:2]
            ls = np.array([l for f in faces for l in me.polygons[f].loop_indices]); co = np.array([uv.data[int(l)].uv[:] for l in ls])
            own = np.median(P[np.clip(((co[:, 1] % 1) * h).astype(int), 0, h - 1), np.clip(((co[:, 0] % 1) * w).astype(int), 0, w - 1), :3], axis=0)
            want = np.maximum(own, 0.0588)    # near black, linear 0.004 (gloss black)
            name = flags.get('--into') if isinstance(flags.get('--into'), str) else None
            if name is None:                  # the trim material that already covers most of the body
                cand = {}
                for p in me.polygons:
                    t = me.materials[p.material_index] if p.material_index < len(me.materials) else None
                    if t is not None and t.get('hpr_preset') == 'gloss_black': cand[t.name] = cand.get(t.name, 0) + p.area
                name = max(cand, key=cand.get) if cand else None
            patch = None
            if name:
                im = bpy.data.materials[name].node_tree.nodes['DiffuseTextureSampler'].image; patch, col, score = even_patch(im, want)
                if score > 0.12: print('PANEL no even %s patch in %s (%.2f off): a new trim material is needed' % (want.round(2), im.name, score)); name = None
            if name is None:
                name = H.new_hex_id(); t = bpy.data.materials.new(name); t.use_nodes = True
                b = next(n for n in t.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); lin = [((c + 0.055) / 1.055) ** 2.4 for c in want]
                b.inputs['Base Color'].default_value = (*lin, 1)
                old = sys.argv; sys.argv = old[:old.index('--') + 1] + ['gloss_black', name]
                runpy.run_path(os.path.join(H.HERE, 'apply_preset.py'), run_name='__main__'); sys.argv = old
                patch, col = (0.25, 0.25, 0.75, 0.75), want
            t = bpy.data.materials[name]
            if t.name not in [x.name for x in me.materials if x]: me.materials.append(t)
            mi = [x.name if x else '' for x in me.materials].index(t.name)
            lo, hi = co.min(0), co.max(0); k = (co - lo) / np.maximum(hi - lo, 1e-6)      # keep the layout (tangents stay valid)
            new = np.array(patch[:2]) + k * (np.array(patch[2:]) - np.array(patch[:2]))
            for ln in ('UVMap', 'UV3Map', 'UV6Map'):
                lay = me.uv_layers.get(ln)
                if lay is None: continue
                for l, c in zip(ls, new): lay.data[int(l)].uv = c
            for f in faces: me.polygons[f].material_index = mi
            me.update(); done += 1
            print('PANEL %s: %d faces, %.2f m2 of body panel moved from badge %s to gloss trim %s (colour %s)' % (o.name, len(faces), area, m.name, t.name, np.round(col, 3)))
print('PANEL done: %d' % done)
if done: H.save(flags)
