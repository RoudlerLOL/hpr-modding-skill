"""blender -b car.blend --python lightbar_render.py -- out.png : close-up of the siren glass (front-left, above), file's own materials"""
import bpy, sys
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
pts = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    for p in o.data.polygons:
        m = o.data.materials[p.material_index] if p.material_index < len(o.data.materials) else None
        if m and m.get('shader_type') == 'Vehicle_Glass_LocalEmissive_Coloured': pts.append(o.matrix_world @ p.center)
top = [p for p in pts if p.z > max(q.z for q in pts) - 0.4] or pts
c = sum(top, Vector()) / len(top); w = max(abs(p.x - c.x) for p in top) + 0.3
sc = bpy.context.scene
cam = bpy.data.objects.new('lbcam', bpy.data.cameras.new('lbcam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = c + Vector((0.0, -2.2 * w - 0.6, 0.9 * w + 0.3))
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sun = bpy.data.objects.new('lbsun', bpy.data.lights.new('lbsun', 'SUN')); sun.data.energy = 3; sc.collection.objects.link(sun); sun.rotation_euler = (0.6, 0.2, 0.3)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 600, 300; sc.render.filepath = out
if sc.world is None: sc.world = bpy.data.worlds.new('w')
sc.world.color = (0.3, 0.3, 0.3)
bpy.ops.render.render(write_still=True)
