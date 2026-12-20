"""blender -b <cop.blend> --python bake_cop_livery.py
Burnout cop liveries can leave areas at alpha 0 where Burnout shows its own (white) cop paint; in HPR those show the
slot's paint (dark on e.g. the 930). Bake: rgb = lerp(body colour, rgb, a), alpha = 1, body colour = median colour of
the fully opaque texels. No-op when the livery is already opaque. Saves."""
import bpy, sys, numpy as np
# Burnout PCPD paint = dark navy (user, LM Classic); pass "r,g,b" (texture values, sRGB-encoded) to override, "body" = median opaque colour
_rest = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
_a = _rest[0] if _rest else '0.07,0.10,0.26'
FILL = None if _a == 'body' else np.array([float(x) for x in _a.split(',')], dtype=np.float32)
for m in bpy.data.materials:
    if m.users and 'PaintGloss' in str(m.get('shader_type', '')) and 'Livery' in str(m.get('shader_type', '')):
        n = m.node_tree.nodes.get('DiffuseTextureSampler')
        if not n or not n.image: continue
        im = n.image; p = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4)
        if (p[:, 3] < 0.95).mean() < 0.005: print('BAKE %s already opaque' % im.name); continue
        body = np.median(p[p[:, 3] > 0.95, :3], 0) if FILL is None else FILL; a = p[:, 3:4]
        p[:, :3] = body * (1 - a) + p[:, :3] * a; p[:, 3] = 1.0
        im.pixels = p.ravel(); im.pack(); print('BAKE %s filled with body colour %s' % (im.name, np.round(body, 2)))
bpy.ops.wm.save_mainfile()
