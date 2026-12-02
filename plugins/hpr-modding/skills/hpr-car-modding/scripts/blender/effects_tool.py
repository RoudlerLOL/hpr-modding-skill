"""List, hide, delete or duplicate the car's effects (in place). For requests like "no headlight/taillight glow effects",
"delete that effect", "duplicate the nitro/boost effect".
Usage:
  blender -b <build.blend> --python effects_tool.py -- list
  blender -b <build.blend> --python effects_tool.py -- hide      <selection> [--save]   (copies moved 5 m under the car: the usual way)
  blender -b <build.blend> --python effects_tool.py -- unhide    <selection> [--save]
  blender -b <build.blend> --python effects_tool.py -- delete    <selection> [--save]
  blender -b <build.blend> --python effects_tool.py -- duplicate <selection> [--times 1] [--offset x,y,z] [--save]
Selection: --id 577179[,..]  --root Effect_5[,..]  --kind front_lamp|rear_lamp|rear_centre_high|exhaust|wheel|under|roof|other
Effects = root empties with an EffectId in the *_Effects collection; each child is one copy (position) on the car.
The kind is a GUESS from where the copies sit (front lamp height -> headlight glow/beam; rear lamp height -> tail/brake glow;
rear centre high -> third brake; rear low near the centre -> exhaust/boost/backfire). Effect IDs differ per car, so check
'list' (and a render) before hiding or deleting: on one car boost effects were once mistaken for tail glows.
Hidden copies stay in the bundle (counts unchanged); delete removes them; duplicate adds copies under the same root
(same EffectId), e.g. more boost flames. Always report the counts before/after."""
import bpy, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
eff = H.sub('_Effects')
if eff is None: raise SystemExit('ERR no *_Effects collection (create_structure.py makes it)')
roots = sorted([o for o in eff.objects if o.parent is None], key=lambda o: o.name)
meshes = H.collection_meshes(H.sub('_Graphics'))
if meshes:
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
else:
    pts = [c.matrix_world.translation for r in roots for c in r.children]
YMIN, YMAX = min(p.y for p in pts), max(p.y for p in pts); ZMIN, ZMAX = min(p.z for p in pts), max(p.z for p in pts); L = YMAX - YMIN

def kind(p):
    if p.z < ZMIN - 1: return 'hidden'
    h = (p.z - ZMIN) / max(ZMAX - ZMIN, 1e-6)
    if p.y < YMIN + 0.2 * L and 0.25 < h < 0.75: return 'front_lamp'
    if p.y > YMAX - 0.2 * L and abs(p.x) < 0.25 and h >= 0.55: return 'rear_centre_high'
    if p.y > YMAX - 0.2 * L and abs(p.x) < 0.65 and h < 0.35: return 'exhaust'
    if p.y > YMAX - 0.2 * L and 0.3 <= h < 0.8: return 'rear_lamp'
    if h < 0.25 and abs(p.x) > 0.6: return 'wheel'
    if h < 0.15: return 'under'
    if h > 0.85: return 'roof'
    return 'other'

def root_kind(r):
    ks = [kind(c.matrix_world.translation) for c in r.children]
    return max(set(ks), key=ks.count) if ks else 'no copies'

def counts(): return len([o for o in eff.objects if o.parent is None]), len([o for o in eff.objects if o.parent is not None])

op = pos[0] if pos else 'list'
if op == 'list':
    for r in roots:
        cs = [c.matrix_world.translation for c in r.children]
        print('EFF %-22s id %-8s copies %d  kind %-16s at %s' % (r.name, r.get('EffectId'), len(cs), root_kind(r),
              ' '.join('(%.2f,%.2f,%.2f)' % tuple(p) for p in cs[:4]) + (' ...' if len(cs) > 4 else '')))
    print('EFF total: %d roots, %d copies' % counts()); sys.exit(0)

ids = set(flags['--id'].split(',')) if isinstance(flags.get('--id'), str) else set()
names = set(flags['--root'].split(',')) if isinstance(flags.get('--root'), str) else set()
kinds = set(flags['--kind'].split(',')) if isinstance(flags.get('--kind'), str) else set()
if not (ids or names or kinds): raise SystemExit('ERR give a selection: --id / --root / --kind (run list first)')
sel = [r for r in roots if str(r.get('EffectId')) in ids or r.name.split('.')[0] in names or r.name in names or root_kind(r) in kinds]
if not sel: raise SystemExit('ERR nothing matched the selection (run list)')
b = counts()
for r in sel:
    if op == 'hide':
        for c in r.children: c.matrix_world.translation = c.matrix_world.translation - Vector((0, 0, 5)) if kind(c.matrix_world.translation) != 'hidden' else c.matrix_world.translation
    elif op == 'unhide':
        for c in r.children:
            if kind(c.matrix_world.translation) == 'hidden': c.matrix_world.translation = c.matrix_world.translation + Vector((0, 0, 5))
    elif op == 'delete':
        for c in list(r.children): bpy.data.objects.remove(c)
        bpy.data.objects.remove(r)
    elif op == 'duplicate':
        n = int(flags['--times']) if isinstance(flags.get('--times'), str) else 1
        off = Vector(map(float, flags['--offset'].split(','))) if isinstance(flags.get('--offset'), str) else Vector()
        base = list(r.children); k = len(base)
        for t in range(n):
            for c in base:
                d = c.copy(); eff.objects.link(d); d.parent = r; d.matrix_world = c.matrix_world.copy()
                d.matrix_world.translation = c.matrix_world.translation + off * (t + 1)
                d.name = '%s_copy_%d' % (r.name.split('.')[0], k); k += 1
    else:
        raise SystemExit('ERR unknown operation %s' % op)
    print('EFF %s %s (id %s, kind %s)' % (op, r.name if op != 'delete' else 'done', r.get('EffectId') if op != 'delete' else '-', root_kind(r) if op != 'delete' else '-'))
print('EFF counts: %d roots / %d copies -> %d roots / %d copies' % (*b, *counts()))
H.save(flags)
