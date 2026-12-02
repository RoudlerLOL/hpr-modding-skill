"""Custom (model's own) tyres: create the motion-blurred tyre texture and assign it (in place).
Usage: blender -b <build.blend> --python make_tyre_blur.py -- [<tyre material> ...] [--amount 0.05] [--axis u|v] [--save]
For each Vehicle_Tyre material (or the ones named), takes its own colour texture (DiffuseTextureSampler), blurs it along the
tread direction (--axis, default u = the circumferential UV axis; box +-amount of the width, default +-1/20, wrapping around),
saves it as a new hex-ID PNG in textures\\build and puts it in BlurDiffuseTextureSampler. The blur normal slot is left empty
(game default) unless it already holds an HPR-format normal. Normal maps are never blurred into the colour slot (GUARD).
Check the axis in a render: if the blur smears across the tread instead of around it, run again with --axis v."""
import bpy, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
AMT = float(flags['--amount']) if isinstance(flags.get('--amount'), str) else 0.05
AXIS = flags.get('--axis', 'u') if isinstance(flags.get('--axis'), str) else 'u'
mats = [bpy.data.materials[n] for n in pos] if pos else [m for m in bpy.data.materials if m.users and m.get('shader_type') == 'Vehicle_Tyre']
tdir = H.texture_dir(flags); done = 0
for m in mats:
    nodes = m.node_tree.nodes; d = nodes.get('DiffuseTextureSampler'); b = nodes.get('BlurDiffuseTextureSampler')
    if d is None or b is None: print('ERR %s: not a tyre material with Diffuse + BlurDiffuse samplers' % m.name); continue
    src = d.image
    if src is None or src.get('is_shared_asset'): print('SKIP %s: no own tyre texture (stock/library tyre)' % m.name); continue
    if H.is_normal_map(src, m): print('GUARD %s: %s is a normal map, not a tyre colour texture' % (m.name, src.name)); continue
    w, h = src.size
    a = np.empty(w * h * 4, dtype=np.float32); src.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    ax = 1 if AXIS == 'u' else 0; n = a.shape[ax]; r = max(1, int(round(n * AMT)))
    c = np.cumsum(np.concatenate([np.take(a, range(n - r, n), axis=ax), a, np.take(a, range(0, r + 1), axis=ax)], axis=ax), axis=ax)
    hi = np.take(c, range(2 * r, 2 * r + n), axis=ax); lo = np.take(c, range(0, n), axis=ax)
    out = (hi - lo) / (2 * r)
    blur = bpy.data.images.new(H.new_hex_id(), w, h, alpha=True); blur.pixels.foreach_set(out.astype(np.float32).ravel())
    blur['is_shared_asset'] = False; H.save_png(blur, tdir)
    b.image = blur
    bn = nodes.get('BlurNormalTextureSampler')
    if bn is not None and bn.image is not None and not H.is_hpr_normal(bn.image): bn.image = None
    print('FIX %s: blurred tyre texture %s (+-%.0f%% along %s) -> BlurDiffuseTextureSampler' % (m.name, blur.name, AMT * 100, AXIS))
    done += 1
print('BLUR done: %d tyre material(s)' % done)
if done: H.save(flags)
