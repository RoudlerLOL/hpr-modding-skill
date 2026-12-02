import bpy, sys, json
from mathutils import Vector
out = {}
out['scene_unit'] = (bpy.context.scene.unit_settings.system, bpy.context.scene.unit_settings.scale_length)
out['collections'] = {c.name: [o.name for o in c.objects] for c in bpy.data.collections}
objs = []
for o in bpy.data.objects:
    d = {'name': o.name, 'type': o.type, 'parent': o.parent.name if o.parent else None,
         'loc': [round(x, 3) for x in o.matrix_world.translation], 'scale': [round(x, 3) for x in o.scale],
         'rot': [round(x, 3) for x in o.rotation_euler]}
    if o.type == 'MESH':
        me = o.data
        vs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        d['bbmin'] = [round(min(v[i] for v in vs), 3) for i in range(3)]
        d['bbmax'] = [round(max(v[i] for v in vs), 3) for i in range(3)]
        d['verts'] = len(me.vertices); d['faces'] = len(me.polygons)
        d['mats'] = [s.material.name if s.material else None for s in o.material_slots]
        d['uv'] = [u.name for u in me.uv_layers]
        d['col'] = [(a.name, a.domain, a.data_type) for a in me.color_attributes]
        d['mods'] = [m.type for m in o.modifiers]
        d['data_users'] = me.users
    objs.append(d)
out['objects'] = objs
mats = {}
for m in bpy.data.materials:
    info = {'users': m.users}
    if m.node_tree:
        info['nodes'] = [(n.type, n.name, n.image.name if getattr(n, 'image', None) else None,
                          getattr(n, 'layer_name', None) or getattr(n, 'attribute_name', None)) for n in m.node_tree.nodes]
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                info['base'] = [round(x, 3) for x in n.inputs['Base Color'].default_value]
                info['links'] = {i.name: i.links[0].from_node.name for i in n.inputs if i.is_linked}
    mats[m.name] = info
out['materials'] = mats
out['images'] = {i.name: (list(i.size), i.filepath, bool(i.packed_file)) for i in bpy.data.images}
json.dump(out, open(sys.argv[sys.argv.index('--') + 1], 'w'), indent=1)
print('DONE')
