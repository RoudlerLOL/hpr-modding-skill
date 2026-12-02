"""Skin the build to the stock skeleton (in place): every vertex weighted, the steering wheel on the steering bone.
Usage: blender -b <build.blend> --python skin_build.py -- [--steer <material or object names, comma>] [--steer-bone Sensor_XXX]
                                                          [--root Sensor_000] [--render <prefix>] [--save]
Without skinning a car has no damage deformation and the steering wheel (and any wing) can't move: the exporter needs
every graphics vertex weighted to a bone of the skeleton.
1. Unweighted vertices of every _Graphics mesh -> the root bone (Sensor_000), weight 1 (as on the Chiron).
2. Steering wheel -> the steering bone, weight 1 (all other weights removed): by --steer names, else islands whose material
   or object is named like a steering wheel (steer/lenkrad/volant), else --steer-box xmin,ymin,zmin,xmax,ymax,zmax (faces fully
   inside, world metres). No guessing by shape: a wrong pick turns the dashboard. STEER lines say what was picked; --render draws
   the picked faces red so you can check it. Best: keep the steering wheel as its own object/material from the source.
Then run place_driver.py to put the steering bone on the wheel centre and the driver in the seat. Back up first."""
import bpy, bmesh, os, sys, re, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
arm = H.armature()
if arm is None: raise SystemExit('ERR no skeleton: run create_structure.py first')
ROOT = flags.get('--root') if isinstance(flags.get('--root'), str) else arm.data.bones[0].name
_, STEER_BONE = H.steering_bone(flags)
names = set(flags['--steer'].split(',')) if isinstance(flags.get('--steer'), str) else set()
BOX = None
if isinstance(flags.get('--steer-box'), str):
    b6 = [float(x) for x in flags['--steer-box'].split(',')]; BOX = (Vector(b6[:3]), Vector(b6[3:]))
STEER_RX = re.compile(r'steer|lenkrad|volant|stuur', re.I)
meshes = H.collection_meshes(H.sub('_Graphics'))

# 1. weights: root for everything unweighted
for o in meshes:
    for b in arm.data.bones:
        if o.vertex_groups.get(b.name) is None: o.vertex_groups.new(name=b.name)
    root = o.vertex_groups[ROOT]
    un = [v.index for v in o.data.vertices if not any(g.weight > 0 for g in v.groups)]
    if un: root.add(un, 1.0, 'REPLACE')
    if not any(m.type == 'ARMATURE' for m in o.modifiers):
        md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    print('SKIN %-14s %d unweighted verts -> %s' % (o.name, len(un), ROOT))

# 2. steering wheel
if STEER_BONE is None:
    print('ERR no steering bone found: pass --steer-bone Sensor_XXX')
else:
    head = arm.matrix_world @ arm.data.bones[STEER_BONE].head_local
    picked = []
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); mw = o.matrix_world
        slot_names = [s.material.name if s.material else '' for s in o.material_slots]
        named = [f for f in bm.faces if slot_names[f.material_index] in names or STEER_RX.search(slot_names[f.material_index]) or STEER_RX.search(o.name)]
        if named:
            picked.append((o, {v.index for f in named for v in f.verts}, 'by name')); bm.free(); continue
        if names and not BOX: bm.free(); continue
        if BOX:
            inside = [f for f in bm.faces if all(BOX[0][i] <= (mw @ v.co)[i] <= BOX[1][i] for v in f.verts for i in range(3))]
            if inside: picked.append((o, {v.index for f in inside for v in f.verts}, 'inside --steer-box'))
        bm.free()
    if not picked:
        print('ERR STEER no steering wheel found by name. Look at a cabin render, then pass --steer <material/object names> or '
              '--steer-box xmin,ymin,zmin,xmax,ymax,zmax (world metres, faces fully inside). Never guess: a wrong pick makes the dash turn.')
    for o, vids, why in picked:
        vids = list(vids)
        for g in o.vertex_groups:
            if g.name != STEER_BONE: g.remove(vids)
        o.vertex_groups[STEER_BONE].add(vids, 1.0, 'REPLACE')
        print('STEER %s: %d verts -> %s (%s)' % (o.name, len(vids), STEER_BONE, why))
    if picked and isinstance(flags.get('--render'), str):
        for o, vids, why in picked:
            red = bpy.data.materials.new('STEER_CHECK'); red.diffuse_color = (1, 0, 0, 1)
            o.data.materials.append(red); ri = len(o.material_slots) - 1; vs = set(vids)
            for p in o.data.polygons:
                if all(v in vs for v in p.vertices): p.material_index = ri
        for o in meshes:   # cutaway for the check render only (never saved): keep the cockpit around the wheel, drop the roof
            bmc = bmesh.new(); bmc.from_mesh(o.data); mw = o.matrix_world
            far = [f for f in bmc.faces if ((mw @ f.calc_center_median()) - head).length > 0.7 or (mw @ f.calc_center_median()).z > head.z + 0.3]
            bmesh.ops.delete(bmc, geom=far, context='FACES'); bmc.to_mesh(o.data); bmc.free()
        cam = bpy.data.objects.new('STEERcam', bpy.data.cameras.new('STEERcam')); bpy.context.scene.collection.objects.link(cam)
        cam.location = head + Vector((0, 0.75, 0.3)); cam.rotation_euler = (math.radians(72), 0, math.radians(180))
        sc = bpy.context.scene; sc.camera = cam; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = 900, 600
        sc.display.shading.color_type = 'MATERIAL'; sc.render.filepath = flags['--render'] + '_steering.png'
        bpy.ops.render.render(write_still=True); print('STEER render', sc.render.filepath, '(red = picked as the steering wheel; NOT saved into the blend)')
        flags.pop('--save', None)   # never save the check colours
H.save(flags)
