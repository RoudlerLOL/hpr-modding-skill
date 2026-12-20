"""blender -b <car.blend> --python recolour_rims.py -- <grey level 0..1, e.g. 0.25>
Rim textures (Vehicle_Wheel_Opaque / Vehicle_Wheel_1Bit_Alpha diffuse, non-shared): RGB -> neutral grey = luminance * level
(keeps the texture's shading and alpha cut-out, removes tint such as the LM Classic's gold). Saves."""
import bpy, sys, numpy as np
k = float(sys.argv[sys.argv.index('--') + 1])
seen = set()
for m in bpy.data.materials:
    if m.users and m.get('shader_type') in ('Vehicle_Wheel_Opaque', 'Vehicle_Wheel_1Bit_Alpha') and m.node_tree:
        n = m.node_tree.nodes.get('DiffuseTextureSampler')
        if n and n.image and n.image.name not in seen and not n.image.get('is_shared_asset'):
            im = n.image; seen.add(im.name); p = np.array(im.pixels[:]).reshape(-1, 4)
            l = (0.299 * p[:, 0] + 0.587 * p[:, 1] + 0.114 * p[:, 2]) * k
            p[:, 0] = p[:, 1] = p[:, 2] = l; im.pixels = p.ravel(); im.pack()
            print('RIM %s (%s) -> grey x%.2f' % (im.name, m.get('shader_type'), k))
bpy.ops.wm.save_mainfile()
