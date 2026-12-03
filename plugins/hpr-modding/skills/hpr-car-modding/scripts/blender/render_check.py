"""LOOK at the car: EEVEE renders from 4 sides (front 3/4, rear 3/4, side, top), empties hidden. Read-only.
Usage: blender -b <build.blend> --python render_check.py -- <out prefix> [--close]
--close adds close-ups: rear lamps (rear_close), front lamps (front_close), side glass + badges (side_close).
The audit cannot see colours. After every material step, and before reporting ANYTHING as fixed, render and look: black trim
must be black, glass dark, lamps right, nothing white or missing that wasn't before. Compare with the previous renders."""
import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1400, 800
for o in bpy.data.objects:
    if o.type in ('EMPTY', 'ARMATURE'): o.hide_render = True
w = bpy.data.worlds.new('rc'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.56, 0.6, 1); bg.inputs[1].default_value = 1.0; sc.world = w
pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() for c in o.bound_box]
ctr = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
cam = bpy.data.objects.new('rc', bpy.data.cameras.new('rc')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
views = [('front34', (-1, -1.1, 0.45), 7.5), ('rear34', (1, 1.1, 0.45), 7.5), ('side', (-1, 0, 0.12), 7.5), ('top', (0.0001, 0, 1), 7.5)]
if '--close' in sys.argv: views += [('rear_close', (0.25, 1, 0.12), 3.6), ('front_close', (-0.25, -1, 0.15), 3.6), ('side_close', (-1, -0.15, 0.1), 3.4)]
for name, d, dist in views:
    cam.location = ctr + Vector(d).normalized() * dist; cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (out, name); bpy.ops.render.render(write_still=True); print('RENDER', sc.render.filepath)
if '--close' in sys.argv:   # the rear plate, straight on, from just behind the bumper (plate = the material with the game plate texture)
    pl = [o.matrix_world @ p.center for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() for p in o.data.polygons
          if p.material_index < len(o.material_slots) and o.material_slots[p.material_index].material and o.material_slots[p.material_index].material.node_tree
          and any(n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('10_C3_82_CD') for n in o.material_slots[p.material_index].material.node_tree.nodes)]
    pl = [c for c in pl if c.y > ctr.y] or pl
    if pl:
        t = sum(pl, Vector()) / len(pl); cam.location = t + Vector((0.35, 1.4, 0.15))
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = '%s_plate_close.png' % out; bpy.ops.render.render(write_still=True); print('RENDER', sc.render.filepath)
    else: print('RENDER no plate found (no face uses the game plate texture 10_C3_82_CD)')
