"""Put the steering bone on the steering wheel and the driver (the _Driver empty) in the seat (in place).
Usage: blender -b <build.blend> --python place_driver.py -- --reference <ref_slot.blend> [--steer-bone Sensor_XXX] [--check] [--save]
How the Driver empty works (from the HPR add-ons): it is the game's anchor for the driver model, stored as an offset in the car
frame. On every car measured (Chiron, Regera, Huracan, stock Z06) it sits at a fixed offset from the steering-wheel centre:
about 0.36 m towards the car's centre line, about 0.80 m BELOW the wheel centre, and within ~7 cm fore/aft of it.
Method: 1) steering bone head -> centre of the steering-wheel verts (part 1, weighted to the steering bone);
2) driver = the stock car's driver + (new steering centre - stock steering bone), i.e. the stock seating kept relative to the
wheel; 3) check against the measured offsets (DRV CHECK lines; warns over 10 cm). --check only reports."""
import bpy, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
arm, bone = H.steering_bone(flags)
if arm is None or bone is None: raise SystemExit('ERR steering bone not found: pass --steer-bone Sensor_XXX')
centre = H.group_centre(bone)
if centre is None: raise SystemExit('ERR no steering-wheel verts are skinned to the steering bone %s: the wheel will not turn in game. Weight the steering wheel (part 1) to %s' % (bone, bone))
head_w = arm.matrix_world @ arm.data.bones[bone].head_local
print('DRV steering bone %s: head %.3f %.3f %.3f, wheel centre %.3f %.3f %.3f (off by %.0f mm)' % (bone, *head_w, *centre, (head_w - centre).length * 1000))
drv = next((o for o in bpy.data.objects if o.type == 'EMPTY' and any(c.name.endswith('_Driver') for c in o.users_collection)), None)
if drv is None: raise SystemExit('ERR no driver empty in a *_Driver collection: import the reference structure first')

ref_driver = ref_head = None
if isinstance(flags.get('--reference'), str):
    R = H.load_reference(flags['--reference'])
    ra = min([o for o in R.objects if o.type == 'ARMATURE' and bone in o.data.bones], key=lambda o: len(o.data.bones), default=None)
    rd = next((o for o in R.objects if o.type == 'EMPTY' and o.name.split('.')[0].endswith('_Driver') and o.name not in [x.name for x in bpy.context.scene.objects]), None)
    if ra and rd and bone in ra.data.bones:
        ref_head = ra.matrix_world @ ra.data.bones[bone].head_local; ref_driver = rd.matrix_world.translation.copy()

def expected(c):   # measured offsets, world frame (front = -Y, up = +Z)
    side = -1 if c.x > 0 else 1
    return Vector((c.x + side * 0.36, c.y - 0.02, c.z - 0.80))

if ref_driver is not None:
    new = ref_driver + (centre - ref_head); how = 'stock driver moved with the steering wheel'
else:
    new = expected(centre); how = 'measured offsets (no --reference)'
e = expected(centre); dev = new - e
print('DRV driver now %.3f %.3f %.3f -> %.3f %.3f %.3f (%s)' % (*drv.matrix_world.translation, *new, how))
print('DRV CHECK vs measured offsets: x %+.0f mm, fore/aft %+.0f mm, height %+.0f mm %s' % (
    dev.x * 1000, dev.y * 1000, dev.z * 1000, '' if max(abs(dev.x), abs(dev.y), abs(dev.z)) < 0.10 else '<- WARN over 10 cm: check the seat in a side render'))
if '--check' not in flags:
    old, newhead = H.move_bone_head(arm, bone, centre)
    print('FIX steering bone %s moved to the wheel centre' % bone)
    drv.matrix_world.translation = new
    print('FIX driver empty placed')
    H.save(flags)
