"""blender -b <donor.blend> --python study_donor.py -- <out_dir>
For every material used by LOD0 body/wheel meshes: shader, all custom params, textures (saved as RGB + alpha PNGs),
face count and where on the car it sits."""
import bpy, sys, os, collections
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
L = []
use = collections.defaultdict(list)
for o in bpy.data.objects:
    if o.type != 'MESH' or o.get('renderable_index') != 0 or not o.users_collection: continue
    rt = o.users_collection[0].get('resource_type')
    if rt not in ('GraphicsSpec', 'WheelGraphicsSpec'): continue
    for p in o.data.polygons:
        m = o.data.materials[p.material_index]
        use[m.name].append((o.matrix_world @ p.center, rt, o.name))
saved = set()
def save(im):
    if im.name in saved or not im.size[0]: return
    saved.add(im.name)
    w, h = im.size; px = list(im.pixels)
    rgb = bpy.data.images.new(im.name + '_rgb', w, h); a = bpy.data.images.new(im.name + '_a', w, h)
    prgb = px[:]; pa = px[:]
    for i in range(0, len(px), 4):
        prgb[i + 3] = 1.0; v = px[i + 3]; pa[i] = pa[i + 1] = pa[i + 2] = v; pa[i + 3] = 1.0
    rgb.pixels = prgb; a.pixels = pa
    for x in (rgb, a):
        x.filepath_raw = os.path.join(out, x.name + '.png'); x.file_format = 'PNG'; x.save()
for mn, pts in sorted(use.items(), key=lambda kv: -len(kv[1])):
    m = bpy.data.materials[mn]
    c = sum((p[0] for p in pts), Vector()) / len(pts)
    def fmt(v):
        if isinstance(v, (int, float)): return round(v, 3)
        if hasattr(v, '__len__') and not isinstance(v, str): return [fmt(x) for x in v]
        return v
    params = {k: fmt(m[k]) for k in m.keys() if not k.startswith('_') and k not in ('shader_type',)}
    tx = []
    for n in (m.node_tree.nodes if m.node_tree else []):
        if n.type == 'TEX_IMAGE' and n.image:
            tx.append('%s=%s%s%s' % (n.name, n.image.name, tuple(n.image.size), '(S)' if getattr(n.image, 'is_shared_asset', False) else ''))
            if not getattr(n.image, 'is_shared_asset', False): save(n.image)
    L.append('MAT %s faces=%d %s objs=%s centre=%s\n   shader=%s\n   tex=%s\n   params=%s' % (
        mn, len(pts), pts[0][1], sorted({p[2] for p in pts}), tuple(round(x, 2) for x in c), m.get('shader_type'), tx, params))
open(os.path.join(out, 'study.txt'), 'w').write('\n'.join(L)); print('STUDY', len(L))
