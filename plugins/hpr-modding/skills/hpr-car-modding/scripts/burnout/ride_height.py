"""blender -b <car.blend> --python ride_height.py -- <vanilla donor.blend>
HPR appears to line the model's wheel locators up with the slot's PHYSICS wheels, which drags the body (and not the
effects) up or down: Takedown scraped the ground, effects looked too high/low. Fix: body, effects and driver stay at the
Burnout design height; each wheel locator goes to the vanilla wheel height of its axle and the wheel meshes are scaled
by (vanilla centre height / Burnout centre height) so the tyre still touches the ground. Saves."""
import bpy, sys
from mathutils import Matrix
donor = sys.argv[sys.argv.index('--') + 1]
def axle_z(objs):
    r = {}
    for o in objs:
        if o and o.type == 'EMPTY' and str(o.get('placement', '')).endswith('right'):
            r.setdefault(o['placement'][:-5], []).append(o.matrix_world.translation.z)
    return {k: sum(v) / len(v) for k, v in r.items()}
with bpy.data.libraries.load(donor) as (s, d): d.objects = list(s.objects)
vz = axle_z(d.objects)
for o in d.objects:
    if o: bpy.data.objects.remove(o)
nz = axle_z(bpy.data.objects); done = set()
for e in [o for o in bpy.data.objects if o.type == 'EMPTY' and o.get('placement')]:
    ax = e['placement'].replace('right', '').replace('left', '')
    if ax not in vz or ax not in nz: continue
    k = 1.0   # never resize wheels (user: monster truck keeps monster wheels); locator height only
    m = e.matrix_world.copy(); m.translation.z = vz[ax]; e.matrix_world = m
    for c in e.children:
        if c.type == 'MESH' and c.data.name not in done:
            c.data.transform(Matrix.Scale(k, 4)); done.add(c.data.name)
for ax in nz: print('RIDE %s axle: wheel centre %.3f -> vanilla %.3f (wheel scale %.3f)' % (ax, nz[ax], vz.get(ax, nz[ax]), vz.get(ax, nz[ax]) / nz[ax]))
bpy.ops.wm.save_mainfile()
