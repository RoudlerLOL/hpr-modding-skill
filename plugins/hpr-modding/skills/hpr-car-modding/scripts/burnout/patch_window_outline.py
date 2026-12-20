"""blender -b <car.blend> --python patch_window_outline.py -- <bpr.blend> <burnout window diffuse image>
Burnout paints window frames black through the window texture; HPR glass has no texture, so those strips turn into
glass (chrome / black depending on angle). Window faces whose UV samples a dark texel go to the car's existing
matte plastic (Vehicle_Opaque_Emissive_AO) material. No new materials/IDs."""
import bpy, sys, numpy as np
bpr, img = sys.argv[sys.argv.index('--') + 1:]
with bpy.data.libraries.load(bpr) as (s, d): d.images = [img]
src = d.images[0]; W, H = src.size; px = np.array(src.pixels[:]).reshape(H, W, 4); bpy.data.images.remove(src)
def dark(uv):
    x = int((uv[0] % 1) * W) % W; y = int((uv[1] % 1) * H) % H; return px[y, x, :3].max() < 0.15
for ob in [o for o in bpy.data.objects if o.type == 'MESH']:
    me = ob.data; mats = [m.get('shader_type', '') if m else '' for m in me.materials]
    gi = [i for i, s in enumerate(mats) if s.startswith('Vehicle_Glass_Emissive_Coloured')]
    pi = [i for i, s in enumerate(mats) if s == 'Vehicle_Opaque_Emissive_AO']
    if not gi or not pi: continue
    uv = me.uv_layers['UVMap'].data; k = 0
    for p in me.polygons:
        if p.material_index in gi:
            c = sum((uv[li].uv for li in p.loop_indices), uv[p.loop_indices[0]].uv * 0) / len(p.loop_indices)
            if dark(c): p.material_index = pi[0]; k += 1
    print('WIN %s: %d window faces -> %s (plastic)' % (ob.name, k, me.materials[pi[0]].name))
bpy.ops.wm.save_mainfile()
