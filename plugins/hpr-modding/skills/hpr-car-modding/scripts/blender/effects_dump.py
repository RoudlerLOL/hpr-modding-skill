"""Donor Effects collection: hierarchy, custom props, location (compact). Output to file."""
import bpy, sys
out = open(sys.argv[sys.argv.index('--') + 1], 'w')
col = next(c for c in bpy.data.collections if c.name.endswith('_Effects'))
def props(o): return {k: (list(o[k]) if hasattr(o[k], '__len__') and not isinstance(o[k], str) else o[k]) for k in o.keys() if not k.startswith('_')}
roots = [o for o in col.objects if o.parent is None or o.parent.name not in col.objects]
def walk(o, d):
    out.write('%s%s [%s] loc=%s rot=%s scale=%s %s\n' % ('  ' * d, o.name, o.type, [round(x, 3) for x in o.matrix_world.translation],
              [round(x, 2) for x in o.rotation_euler], [round(x, 2) for x in o.scale], props(o)))
    for c in o.children: walk(c, d + 1)
for r in roots: walk(r, 0)
out.write('COLL props %s\n' % props(col))
out.close(); print('EFX done', len(col.objects))
