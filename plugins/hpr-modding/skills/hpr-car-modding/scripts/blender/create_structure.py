"""Create the HPR structure for a slot directly, with DGIorio's Criterion modding helpers (no copy-paste from a vanilla car).
Usage: blender -b <build.blend> --python create_structure.py -- --slot <slot> --reference <ref_slot.blend> [--save]
Needs the add-on criterion_modding_helpers.py (Criterion modding helpers, by DGIorio) installed in Blender 3.6.
1. Creates VEH_<slot>_MS (GraphicsSpec) with <slot>_Graphics and <slot>_Wheels: one empty per graphics part and per wheel part,
   carrying the stock values only (object_index, renderable_indices with the 255 holes, lod_distances, placement, spinnable,
   wheel positions). No stock meshes, no stock materials.
2. Runs the helper's "Load skeleton/effects/driver data - Need for Speed Hot Pursuit" for the slot, which builds the
   Skeleton, ControlMesh, Effects and Driver collections from the game library (NFSHPR_Library_PC\\VEHICLES\\VEH_<slot>_MS).
Then put the car's meshes under the part/wheel empties (build_<car>.py). Skips anything that already exists. Prints CS lines."""
import bpy, os, sys, importlib
from mathutils import Matrix
from bpy_extras.io_utils import axis_conversion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
slot = str(flags.get('--slot', '')).strip()
if not slot.isdigit(): raise SystemExit('ERR pass --slot <number>, e.g. --slot 380157')
name = 'VEH_%s_MS' % slot

main = bpy.data.collections.get(name)
if main is None:
    main = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(main)
main['resource_type'] = 'GraphicsSpec'
def child(suffix, rtype):
    c = next((c for c in main.children if c.name.endswith(suffix)), None)
    if c is None:
        c = bpy.data.collections.new(slot + suffix); main.children.link(c); print('CS created', c.name)
    c['resource_type'] = rtype
    return c
gcol = child('_Graphics', 'GraphicsSpec'); wcol = child('_Wheels', 'WheelGraphicsSpec')

# 1. part and wheel empties with the stock VALUES (from the reference import)
R = H.load_reference(flags['--reference']) if isinstance(flags.get('--reference'), str) else None
if R is None: raise SystemExit('ERR pass --reference <ref_slot.blend> (the throwaway import of the stock bundle) for the stock layout values')
KEYS = ('object_index', 'renderable_indices', 'lod_distances', 'placement', 'spinnable', 'Flags', 'unknown_0x25', 'unknown_0x19', 'is_shared_asset', 'model_has_tint_data')
have = {(o.get('object_index'), o.get('placement')) for c in (gcol, wcol) for o in c.objects if o.type == 'EMPTY'}
made = 0; idmap = {}
refs = sorted([o for o in R.objects if o.type == 'EMPTY' and 'object_index' in o], key=lambda o: ('.' in o.name, o.name))
for ro in refs:   # right wheels first: a left wheel must be named <right wheel ID>.001 (the exporter mirrors it, no new Model)
    key = (ro.get('object_index'), ro.get('placement'))
    if key in have: continue
    base, _, sfx = ro.name.partition('.')
    nm = (idmap[base] + '.' + sfx) if sfx and base in idmap else H.new_hex_id()
    if not sfx: idmap[base] = nm
    e = bpy.data.objects.new(nm, None)
    for k in KEYS:
        if k in ro: e[k] = ro[k]
    e.matrix_world = ro.matrix_world.copy()
    (wcol if 'placement' in ro else gcol).objects.link(e); made += 1
print('CS part/wheel empties created with stock values: %d' % made)

# 2. skeleton / control mesh / effects / driver from the game library via the Criterion helper
try:
    cmh = importlib.import_module('criterion_modding_helpers')
except ImportError:
    sys.path.insert(0, H.ADDONS); cmh = importlib.import_module('criterion_modding_helpers')
saved_ex = {}
for lc in bpy.context.view_layer.layer_collection.children:   # the helper reads every top-level collection: hide the others
    saved_ex[lc.name] = lc.exclude; lc.exclude = lc.name != name
m = axis_conversion(from_forward='Z', from_up='Y', to_forward='-Y', to_up='Z').to_4x4()
if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
try:
    status = cmh.load_vehicle_data_hp(m)
finally:
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name in saved_ex: lc.exclude = saved_ex[lc.name]
if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
for _ in range(3): bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
for c in main.children:   # drop '.001' left by the reference load on helper-made objects (wheels keep theirs on purpose)
    if c is wcol: continue
    for o in c.objects:
        b = o.name.rsplit('.', 1)[0]
        if '.' in o.name and o.name.rsplit('.', 1)[1].isdigit() and b not in bpy.data.objects: o.name = b
for c in main.children: print('CS collection %-22s %-18s %d objects' % (c.name, c.get('resource_type'), len(c.objects)))
arm = H.armature(); print('CS skeleton: %s bones' % (len(arm.data.bones) if arm else 'NO'), '| helper status', status)
H.save(flags)
