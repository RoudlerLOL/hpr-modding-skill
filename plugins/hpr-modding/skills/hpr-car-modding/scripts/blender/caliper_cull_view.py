"""Render only the right-side caliper parts with backface culling ON (what the game does), from the wheel's outer side."""
import bpy, os, sys
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; tag = sys.argv[sys.argv.index('--') + 2]
sc = bpy.context.scene
keep = set()
for e in bpy.data.objects:
    if e.type == 'EMPTY' and e.get('object_index') in (3, 11): keep.update(c.name for c in e.children)
for o in bpy.data.objects:
    o.hide_render = not (o.name in keep)
for m in bpy.data.materials: m.use_backface_culling = True
for m in bpy.data.materials:
    if m.name == '26_2C_D7_3B':
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED': pass
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
sc.display.shading.single_color = (0.8, 0.15, 0.1); sc.display.shading.show_backface_culling = True
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1400, 700
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.4
for side, x, rot in (('outside_left', 3.0, (1.5708, 0, 1.5708)), ('outside_right', -3.0, (1.5708, 0, -1.5708))):
    cam.location = (x, 0.15, 0.35); cam.rotation_euler = rot
    sc.render.filepath = os.path.join(out, 'caliper_cull_%s_%s.png' % (tag, side)); bpy.ops.render.render(write_still=True)
print('RENDERED')
