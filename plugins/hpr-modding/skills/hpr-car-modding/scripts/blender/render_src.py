"""EEVEE renders of the source model. mode=asis | novc | false.  Usage: -- <outprefix> <mode>"""
import bpy, sys, math, colorsys
from mathutils import Vector
outp, mode = sys.argv[sys.argv.index('--') + 1:][:2]
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.eevee.taa_render_samples = 16
sc.render.film_transparent = False
world = bpy.data.worlds.get('World') or bpy.data.worlds.new('World'); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.35, 0.37, 0.4, 1); bg.inputs['Strength'].default_value = 1.0
meshes = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]
legend = []
if mode in ('novc', 'false'):
    for i, m in enumerate(sorted({s.material for o in meshes for s in o.material_slots if s.material}, key=lambda m: m.name)):
        nt = m.node_tree
        if not nt: continue
        if mode == 'novc':
            for n in nt.nodes:
                if n.type == 'VERTEX_COLOR':
                    for l in list(n.outputs[0].links):
                        to = l.to_socket; nt.links.remove(l)
                        if to.node.type == 'MIX': to.default_value = (1, 1, 1, 1)
                        elif to.node.type == 'BSDF_PRINCIPLED': to.default_value = (0.8, 0.8, 0.8, 1)
                    for l in list(n.outputs[1].links):
                        to = l.to_socket; nt.links.remove(l); to.default_value = 1.0
        else:
            h = (i * 0.618) % 1.0; rgb = colorsys.hsv_to_rgb(h, 0.85, 0.95)
            for n in list(nt.nodes):
                if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
            out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
            em = nt.nodes.new('ShaderNodeBsdfDiffuse'); em.inputs['Color'].default_value = (*rgb, 1)
            nt.links.new(em.outputs[0], out.inputs['Surface']); m.blend_method = 'OPAQUE'
            legend.append('%s = rgb(%d,%d,%d)' % (m.name, rgb[0] * 255, rgb[1] * 255, rgb[2] * 255))
vs = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = Vector(map(min, *[(v.x, v.y, v.z) for v in vs])); mx = Vector(map(max, *[(v.x, v.y, v.z) for v in vs]))
ctr = (mn + mx) / 2; size = (mx - mn).length
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.0
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(30))
cam = bpy.data.cameras.new('cam'); cam.lens = 50; co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
views = {'front34': (-1.0, -1.3, 0.55), 'rear34': (1.0, 1.3, 0.55), 'side': (-1.6, 0.0, 0.25), 'front': (0.0, -1.7, 0.3), 'rear': (0.0, 1.7, 0.3), 'top': (0.0, 0.01, 1.8), 'under': (-0.4, -0.6, -1.0), 'rearclose': (0.25, 1.0, 0.25), 'frontclose': (-0.3, -1.0, 0.2)}
want = sys.argv[sys.argv.index('--') + 3:] or list(views)
for nm in want:
    d = Vector(views[nm]).normalized()
    co.location = ctr + d * size * (0.55 if 'close' in nm else 1.45) + ((Vector((0, 2.0, 0.55)) - ctr) if nm == 'rearclose' else (Vector((0, -2.1, 0.5)) - ctr) if nm == 'frontclose' else Vector())
    tgt = Vector((0, 2.0, 0.55)) if nm == 'rearclose' else Vector((0, -2.1, 0.5)) if nm == 'frontclose' else ctr
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s_%s_%s.png' % (outp, mode, nm)
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath)
if legend: open(outp + '_legend.txt', 'w').write('\n'.join(legend))



