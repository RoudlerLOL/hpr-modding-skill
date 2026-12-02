"""False-colour the islands of HoodLight / EngineTrunkLight (source blend), render close-ups; legend = island id, uv box, faces."""
import bpy, bmesh, sys, os, colorsys
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = 1200, 800
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0; sc.world = w
for o in bpy.data.objects:
    if o.type == 'MESH' and ('Glass' in o.name): o.hide_render = True
leg = []
for nm in ('HoodLight_LightA_0', 'EngineTrunkLight_LightA_0'):
    o = bpy.data.objects[nm]; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); uvl = bm.loops.layers.uv[0]
    seen = set(); isl = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); fs = []
        while st:
            g = st.pop(); fs.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        isl.append(fs)
    me.materials.clear()
    for i, fs in enumerate(isl):
        rgb = colorsys.hsv_to_rgb((i * 0.618) % 1, 0.9, 1.0)
        m = bpy.data.materials.new('%s_i%d' % (nm[:4], i)); m.use_nodes = True; nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*rgb, 1); em.inputs[1].default_value = 1.0
        nt.links.new(em.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
        me.materials.append(m)
        us = [l[uvl].uv for fi in fs for l in bm.faces[fi].loops]
        c = sum((o.matrix_world @ bm.faces[fi].calc_center_median() for fi in fs), Vector()) / len(fs)
        uvb = (int(min(u.x for u in us) * 512), int((1 - max(u.y for u in us)) * 512), int(max(u.x for u in us) * 512), int((1 - min(u.y for u in us)) * 512))
        leg.append('%s i%d faces=%d rgb=(%d,%d,%d) uv=%s centre=%s' % (nm[:4], i, len(fs), rgb[0] * 255, rgb[1] * 255, rgb[2] * 255, uvb, [round(x, 2) for x in c]))
        for fi in fs: bm.faces[fi].material_index = i
    bm.to_mesh(me); bm.free()
open(out + '_legend.txt', 'w').write('\n'.join(leg))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 60
for tag, loc, tgt in (('tail', (-1.9, 7.2, 2.1), (-1.75, 4.7, 1.8)), ('head', (-2.3, -7.4, 2.1), (-1.7, -4.7, 1.4))):
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (out, tag); bpy.ops.render.render(write_still=True); print('RENDERED', sc.render.filepath)
