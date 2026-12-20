"""blender -b <cavalry.blend> --python viewport_render.py -- <out_prefix>   (uses the blend's own materials; does not save)"""
import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene
vis = [o for o in sc.objects if o.type == 'MESH' and o.get('renderable_index') == 0 and o.users_collection and o.users_collection[0].get('resource_type') in ('GraphicsSpec', 'WheelGraphicsSpec')]
for o in sc.objects: o.hide_render = o not in vis
pts = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]; ctr = sum(pts, Vector()) / len(pts)
lo = Vector(map(min, *[tuple(p) for p in pts])); hi = Vector(map(max, *[tuple(p) for p in pts]))
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_ssr = True; sc.eevee.use_bloom = True; sc.eevee.taa_render_samples = 32
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.25, 0.26, 0.28, 1); bg.inputs[1].default_value = 0.8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(55), 0, math.radians(200)); sun.data.energy = 2.5
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x = 1200; sc.render.resolution_y = 700
front = Vector((ctr.x, lo.y, ctr.z - 0.15)); rear = Vector((ctr.x, hi.y, ctr.z - 0.1))
for name, loc, tgt, lens in (('vp_front_low', front + Vector((1.0, -2.2, -0.45)), front, 40), ('vp_rear', rear + Vector((-1.3, 2.6, 0.3)), rear, 40)):
    cam.location = loc; cam.data.lens = lens; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (out, name); bpy.ops.render.render(write_still=True)
print('VPRENDER done')
