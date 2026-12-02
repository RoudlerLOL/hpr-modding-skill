"""Copy the source model's shading (custom normals) onto the build's body meshes (in place). Fixes streaky / faceted paint.
Usage: blender -b <build.blend> --python transfer_normals.py -- <source.blend> [--offset x,y,z] [--scale s] [--check] [--save]
--offset / --scale: how the build moved/scaled the source (build = source * scale + offset), as used by build_<car>.py.
Uses Blender's Data Transfer (custom normals, nearest face, max 1 cm) from the joined source meshes onto every mesh in
_Graphics. Reports the shading deviation (loop normal vs face normal, p95 in degrees) before and after (NRM lines).
Wheels are not touched (their meshes sit at the wheel empties): set their normals in build_<car>.py. Back up first."""
import bpy, os, sys, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
src_path = pos[0]
off = Vector(map(float, flags['--offset'].split(','))) if isinstance(flags.get('--offset'), str) else Vector()
sc = float(flags.get('--scale', 1)) if isinstance(flags.get('--scale'), str) else 1.0

def p95(o):
    me = o.data; me.calc_normals_split(); dv = []
    for p in me.polygons:
        for li in p.loop_indices: dv.append(math.degrees(p.normal.angle(me.loops[li].normal, 0)))
    dv.sort(); return dv[int(len(dv) * .95)] if dv else 0

targets = H.collection_meshes(H.sub('_Graphics'))
for o in targets: print('NRM before %-14s p95 %.1f deg' % (o.name, p95(o)))
if '--check' in flags: sys.exit(0)
with bpy.data.libraries.load(src_path, link=False) as (df, dt): dt.objects = list(df.objects)
src = [o for o in dt.objects if o and o.type == 'MESH']
tmp = bpy.data.collections.new('NRM_SRC'); bpy.context.scene.collection.children.link(tmp)
for o in src: tmp.objects.link(o)
bpy.ops.object.select_all(action='DESELECT')
for o in src: o.select_set(True)
bpy.context.view_layer.objects.active = src[0]; bpy.ops.object.join()
j = bpy.context.view_layer.objects.active
def bbox_c(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
if not isinstance(flags.get('--offset'), str):   # auto: line the bounding boxes up
    off = bbox_c(targets) - bbox_c([j]); print('NRM auto offset (%.3f, %.3f, %.3f)' % tuple(off))
j.matrix_world = Matrix.Translation(off) @ Matrix.Scale(sc, 4) @ j.matrix_world
dgx = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(j, dgx)
gaps = []
for o in targets:
    vs = o.data.vertices; step = max(1, len(vs) // 400)
    for v in list(vs)[::step]:
        hit = tree.find_nearest(j.matrix_world.inverted() @ (o.matrix_world @ v.co))
        if hit[0] is not None: gaps.append((j.matrix_world @ hit[0] - o.matrix_world @ v.co).length)
gaps.sort(); med = gaps[len(gaps) // 2] * 1000 if gaps else 1e9
print('NRM source vs build: median gap %.1f mm' % med)
if med > 5:
    bpy.data.objects.remove(j); bpy.data.collections.remove(tmp)
    raise SystemExit('ERR the source does not line up with the build (median gap %.1f mm > 5): pass --offset x,y,z / --scale s exactly as build_<car>.py moved it. Nothing changed.' % med)
before = {o.name: p95(o) for o in targets}
for o in targets:
    o.data.use_auto_smooth = True
    m = o.modifiers.new('NRM', 'DATA_TRANSFER'); m.object = j; m.use_loop_data = True; m.data_types_loops = {'CUSTOM_NORMAL'}
    m.loop_mapping = 'POLYINTERP_NEAREST'; m.use_max_distance = True; m.max_distance = 0.01
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier=m.name)
    aft = p95(o); print('NRM after  %-14s p95 %.1f deg' % (o.name, aft))
    if aft > before[o.name] + 5: flags.pop('--save', None); print('ERR %s got worse (%.0f -> %.0f deg): NOT saving' % (o.name, before[o.name], aft))
bpy.data.objects.remove(j); bpy.data.collections.remove(tmp)
H.save(flags)
