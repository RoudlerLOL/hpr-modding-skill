"""EEVEE / culled renders of an HPR build. -- <outdir> <tag> <mode> [views]
mode: eevee (material preview as imported nodes) | cull (workbench, backface culling, single colour) | wheels (eevee close-ups)"""
import bpy, sys, os, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
out, tag, mode = a[:3]; views = a[3:]
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.type in ('ARMATURE', 'EMPTY', 'LIGHT', 'CAMERA'): o.hide_render = True
    elif o.type == 'MESH':
        col = o.users_collection[0].name if o.users_collection else ''
        o.hide_render = not (col.endswith('_Graphics') or col.endswith('_Wheels'))
sc.render.resolution_x, sc.render.resolution_y = 1400, 800
w = bpy.data.worlds.new('chk'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.3, 0.31, 0.33, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; sc.world = w
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 2.5; sc.collection.objects.link(sun); sun.rotation_euler = (0.9, 0.0, 2.6)
if mode == 'cull':
    for m in bpy.data.materials: m.use_backface_culling = True
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_backface_culling = True
else:
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_bloom = True; sc.eevee.bloom_intensity = 0.04; sc.eevee.taa_render_samples = 24
    sc.eevee.use_ssr = True
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
V = {'front34': ((-3.6, -4.6, 1.9), (0, -0.2, 0.5)), 'rear34': ((3.6, 4.8, 1.9), (0, 0.3, 0.5)), 'side': ((-6.5, 0.1, 0.9), (0, 0.1, 0.55)), 'below': ((-2.2, -0.2, -1.2), (0, 0, 0.3)), 'archF': ((-1.6, -2.2, 0.15), (-0.8, -1.27, 0.45)), 'diffuser': ((0.0, 3.4, 0.25), (0.0, 2.0, 0.2)), 'plate': ((0.0, 3.1, 0.62), (0.0, 2.05, 0.58)), 'sideL': ((6.5, 0.1, 0.9), (0, 0.1, 0.55)),
     'front': ((0, -6.0, 0.9), (0, 0, 0.55)), 'rear': ((0, 6.0, 0.95), (0, 0, 0.6)), 'top': ((0, 0.01, 7.5), (0, 0, 0)),
     'headlight': ((-1.3, -3.3, 1.0), (-0.6, -2.0, 0.6)), 'taillight': ((-1.2, 3.4, 1.0), (-0.5, 2.0, 0.7)),
     'wheelF': ((-2.3, -1.7, 0.45), (-0.85, -1.27, 0.32)), 'wheelR': ((-2.3, 1.0, 0.5), (-0.85, 1.4, 0.34)),
     'wheelFL': ((2.3, -1.7, 0.45), (0.85, -1.27, 0.32)), 'wheelRL': ((2.3, 1.0, 0.5), (0.85, 1.4, 0.34)), 'mirror': ((-1.6, 0.45, 1.05), (-1.03, -0.40, 0.76)), 'splitter': ((-1.7, -3.1, 1.0), (-0.65, -2.05, 0.15)), 'splitterL': ((1.7, -3.1, 1.0), (0.65, -2.05, 0.15)), 'cabinside':((-2.6, -0.3, 1.0), (0, -0.3, 0.6)), 'cabin': ((-1.6, -2.4, 1.9), (0, -0.4, 0.8)), 'wsclose': ((-0.5, -2.2, 1.5), (0, -0.25, 0.9)), 'sidewin': ((-2.2, 0.35, 1.0), (-0.7, 0.35, 0.86))}
for nm in views or ['front34', 'rear34', 'side']:
    loc, tgt = V[nm]
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, '%s_%s_%s.png' % (tag, mode, nm)); bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)

