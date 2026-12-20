"""blender -b <file.blend> --python front_closeup.py -- <out.png> <bpr|hpr>
Workbench texture view of the front lamps (BPR source: x-forward; HPR build: -y forward). Also prints which material each lamp face uses."""
import bpy, sys, collections
from mathutils import Vector
out, kind = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene
if kind == 'bpr':
    g = next(c for c in bpy.data.collections if c.get('resource_type') == 'GraphicsSpec' and c.name.endswith('_Graphics'))
    vis = []
    for e in g.objects:
        k = [c for c in e.children if c.type == 'MESH']
        if e.type == 'EMPTY' and k and not e.get('is_shattered_glass'): vis.append(min(k, key=lambda c: (c.get('renderable_index', 99), c.get('lod_distance', 1e9))))
    fwd = Vector((1, 0, 0))
else:
    vis = [o for o in sc.objects if o.type == 'MESH' and o.get('renderable_index') == 0 and o.users_collection and o.users_collection[0].get('resource_type') in ('GraphicsSpec', 'WheelGraphicsSpec')]
    fwd = Vector((0, -1, 0))
for o in sc.objects: o.hide_render = o not in vis
for m in bpy.data.materials:      # make the diffuse texture the displayed one
    if m.node_tree:
        n = m.node_tree.nodes.get('DiffuseTextureSampler')
        if n: m.node_tree.nodes.active = n
pts = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
front = max(pts, key=lambda p: p.dot(fwd)).dot(fwd)
ctr = sum(pts, Vector()) / len(pts)
target = ctr + fwd * (front - ctr.dot(fwd)) + Vector((0, 0, -0.05))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
side = fwd.cross(Vector((0, 0, 1)))
cam.location = target + fwd * 2.2 + side * 0.9 + Vector((0, 0, 0.25)); cam.data.lens = 45
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'TEXTURE'; sc.display.shading.light = 'FLAT'
sc.render.resolution_x = 1200; sc.render.resolution_y = 700; sc.render.filepath = out
bpy.ops.render.render(write_still=True)
# lamp faces near the front: material + atlas tile
cnt = collections.Counter()
for o in vis:
    W = o.matrix_world; me = o.data; uv = me.uv_layers[0].data if me.uv_layers else None
    for p in me.polygons:
        c = W @ p.center
        if c.dot(fwd) < front - 0.25 or c.z > 0.95: continue
        m = me.materials[p.material_index]; st = str(m.get('shader_type', '')) if m else ''
        if not any(k in st for k in ('Light', 'Emissive', 'Decal')): continue
        u = sum(uv[i].uv[0] for i in p.loop_indices) / len(p.loop_indices) if uv else 0
        v = sum(uv[i].uv[1] for i in p.loop_indices) / len(p.loop_indices) if uv else 0
        cnt[(m.name, st[:44], round(abs(c.dot(side)), 1), round(u % 1, 1), round(v % 1, 1))] += 1
for k, n in sorted(cnt.items()): print('LAMPFACE', n, k)
