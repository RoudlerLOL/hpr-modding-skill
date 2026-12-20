"""blender -b <racer.blend> --python overlay_uv_fix.py
livery_split overlays use a 1Bit decal shader that samples its diffuse with the first UV set (UVMap), but the Burnout
livery is laid out on UV3Map -> overlay showed the wrong (black) area. Copy UV3Map -> UVMap on the overlay faces. Saves.
Overlay materials are found as 1Bit decals whose image has the same RGB as a PaintGloss livery image."""
import bpy, numpy as np
def img(m):
    n = m.node_tree.nodes.get('DiffuseTextureSampler') if m and m.node_tree else None
    return n.image if n and n.image and n.image.size[0] else None
def rgb(im): return np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)[::997, :3]
paint = [rgb(img(m)) for m in bpy.data.materials if m.users and 'PaintGloss' in str(m.get('shader_type', '')) and 'Livery' in str(m.get('shader_type', '')) and img(m)]
def is_overlay(m):
    if not m or m.get('shader_type') != 'Vehicle_1Bit_Textured_NormalMapped_Emissive_AO_Livery' or not img(m): return False
    r = rgb(img(m)); return any(p.shape == r.shape and np.abs(p - r).max() < 0.02 for p in paint)
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    me = o.data
    if 'UV3Map' not in me.uv_layers: continue
    idx = {i for i, m in enumerate(me.materials) if is_overlay(m)}
    if not idx: continue
    uv0 = me.uv_layers[0].data; uv3 = me.uv_layers['UV3Map'].data; n = 0
    for p in me.polygons:
        if p.material_index in idx:
            for li in p.loop_indices: uv0[li].uv = uv3[li].uv
            n += 1
    print('UVFIX %s: %s -> %d overlay faces now use livery UVs (UV0 = %s)' % (o.name, [me.materials[i].name for i in idx], n, me.uv_layers[0].name))
bpy.ops.wm.save_mainfile()
