"""blender -b <bpr_import.blend> --python inspect_bpr.py -- <out_dir>
Dump the Burnout wheel + light/paint materials and render the wheel."""
import bpy, sys, os, math, collections
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
L = []
for c in bpy.data.collections:
    L.append('COLL %s rt=%s %s' % (c.name, c.get('resource_type'), dict(collections.Counter(o.type for o in c.objects))))
wcol = [c for c in bpy.data.collections if c.get('resource_type') == 'WheelGraphicsSpec' and c.name.endswith('_Graphics')]
for c in wcol:
    for o in c.objects:
        L.append('WOBJ %s type=%s parent=%s keys=%s' % (o.name, o.type, o.parent.name if o.parent else None, {k: o[k] for k in o.keys() if not k.startswith('_') and not hasattr(o[k], '__len__') or isinstance(o[k], str)}))
        if o.type == 'MESH':
            me = o.data; per = collections.Counter(p.material_index for p in me.polygons)
            vs = [v.co for v in me.vertices]
            mn = Vector(map(min, *[tuple(v) for v in vs])); mx = Vector(map(max, *[tuple(v) for v in vs]))
            L.append('   bbox %s..%s size %s' % (tuple(round(x, 3) for x in mn), tuple(round(x, 3) for x in mx), tuple(round(b - a, 3) for a, b in zip(mn, mx))))
            for i, m in enumerate(me.materials):
                tx = [(n.name, n.image.name, tuple(n.image.size)) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image] if m and m.node_tree else []
                # radial extent of this material's verts around the wheel axis (x is axle in Burnout wheel space?)
                vi = {v for p in me.polygons if p.material_index == i for v in p.vertices}
                ax = {}
                for a in range(3):
                    o1, o2 = [k for k in range(3) if k != a]
                    rs = [math.hypot(me.vertices[v].co[o1], me.vertices[v].co[o2]) for v in vi] or [0]
                    ax[a] = (round(min(rs), 3), round(max(rs), 3))
                L.append('   MAT %-14s faces=%4d shader=%s radial_by_axis=%s tex=%s' % (m.name if m else None, per[i], m.get('shader_type') if m else None, ax, tx))
for c in bpy.data.collections:
    if c.get('resource_type') == 'WheelSpecs':
        for o in c.objects:
            L.append('WSPEC %s side=%s loc=%s scale=%s rot=%s' % (o.name, o.get('WheelSide'), tuple(round(x, 3) for x in o.matrix_world.translation), tuple(round(x, 3) for x in o.scale), tuple(round(math.degrees(x), 1) for x in o.rotation_euler)))
for m in bpy.data.materials:
    st = str(m.get('shader_type', ''))
    if any(k in st for k in ('Light', 'Paint', 'Window', 'Police', 'Decal', 'CarGuts', 'Chrome')):
        tx = [(n.name, n.image.name, tuple(n.image.size)) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image] if m.node_tree else []
        ps = {k: [round(x, 3) for x in m[k]] for k in m.keys() if k.startswith('PixelShaderConstantsInstanceData')}
        L.append('BMAT %s %s tex=%s ps=%s' % (m.name, st, tx, ps))
open(os.path.join(out, 'inspect.txt'), 'w').write('\n'.join(L))
# render LOD0 wheel alone
sc = bpy.context.scene
for o in sc.objects: o.hide_render = True
wm = [o for c in wcol for o in c.objects if o.type == 'MESH']
best = max(wm, key=lambda o: len(o.data.polygons))
best.hide_render = False
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
ctr = best.matrix_world @ (sum((Vector(b) for b in best.bound_box), Vector()) / 8)
for name, d in (('wheel_side', Vector((0, 1.2, 0))), ('wheel_34', Vector((0.8, 0.9, 0.3)))):
    cam.location = ctr + d; cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'; sc.display.shading.light = 'STUDIO'
    sc.render.resolution_x = sc.render.resolution_y = 600; sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
print('INSPECT done', best.name)
