"""In-place fix on the user's edited TVR blend (user: the steering wheel flies out when turning).
The build moved Sensor_009 (the Viper's steering bone, LHD at x +0.386) to the TVR's RHD wheel centre, but the ID save brought the bone
back to the Viper position; the exporter takes the sensor position from bone.head_local, so in game the wheel turned around a pivot ~0.75 m
away. Move the bone (head + tail) to the centre of the steering-wheel mesh (part 1) again. Also re-checks the library texture names.
Backup: backups\TVR_172840_build_user_edit_round1.blend"""
import bpy, os
from mathutils import Vector
gc = next(c for c in bpy.data.collections if c.name.endswith('_Graphics'))
p1 = next(e for e in gc.objects if e.type == 'EMPTY' and e['object_index'] == 1)
steer = next(c for c in p1.children if c.type == 'MESH' and c.get('renderable_index') == 0)
vs = [steer.matrix_world @ v.co for v in steer.data.vertices]
C = Vector([(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2 for i in range(3)])
print('FIX steering mesh %s: %d verts, groups %s, centre world %s' % (steer.name, len(vs), [g.name for g in steer.vertex_groups], [round(x, 3) for x in C]))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones['Sensor_009']; old = eb.head.copy()
d = arm.matrix_world.inverted() @ C - eb.head; eb.head += d; eb.tail += d
bpy.ops.object.mode_set(mode='OBJECT')
b = arm.data.bones['Sensor_009']
print('FIX Sensor_009 head %s -> %s (armature space), world %s' % ([round(x, 3) for x in old], [round(x, 3) for x in b.head_local], [round(x, 3) for x in arm.matrix_world @ b.head_local]))
LIB = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC', 'Texture')
for im in bpy.data.images:
    if not im.get('is_shared_asset'): continue
    rev = '_'.join(reversed(im.name.split('.')[0].split('_')))
    if not os.path.exists(os.path.join(LIB, im.name + '.dds')) and os.path.exists(os.path.join(LIB, rev + '.dds')):
        print('FIX library texture %s -> %s' % (im.name, rev)); im.name = rev; im.filepath = os.path.join(LIB, rev + '.dds')
bad = [im.name for im in bpy.data.images if im.get('is_shared_asset') and not os.path.exists(os.path.join(LIB, im.name + '.dds'))]
print('FIX library textures missing:', bad)
bpy.ops.wm.save_mainfile(); print('FIX SAVED', bpy.data.filepath)
