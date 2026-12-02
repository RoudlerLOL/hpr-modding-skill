"""Find the side-mirror glass and give it the mirror preset (Huracan mirror values) (in place).
Usage: blender -b <build.blend> --python find_mirrors.py -- [--assign] [--save]
Mirror glass = per side, the largest flat island that faces backwards (+Y), sits outboard (|x| > 0.7 m), at mirror height
(0.75-1.35 m) in the front half of the car, 0.005-0.06 m2. Without --assign it only reports (MIRROR lines).
--assign moves those faces onto their own material with the 'mirror' preset. Back up first."""
import bpy, bmesh, os, sys, runpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()

def find():
    found = {}
    for o in H.collection_meshes(H.sub('_Graphics')):
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        mw = o.matrix_world; n3 = mw.inverted().transposed().to_3x3()
        cand = [f for f in bm.faces if (n3 @ f.normal).normalized().y > 0.75]
        for isl in H.islands(bm, cand):
            a = sum(f.calc_area() for f in isl) * abs(mw.determinant()) ** (2 / 3)
            c = mw @ (sum((f.calc_center_median() * f.calc_area() for f in isl), Vector()) / max(1e-9, sum(f.calc_area() for f in isl)))
            if 0.005 < a < 0.06 and abs(c.x) > 0.7 and 0.75 < c.z < 1.35 and c.y < 0.6:
                side = 'left' if c.x > 0 else 'right'
                if side not in found or a > found[side][0]: found[side] = (a, o, [f.index for f in isl], c)
        bm.free()
    return found

found = find()
for side in ('left', 'right'):
    if side not in found: print('MIRROR %s: NOT FOUND (mirror glass may be fused or oddly placed: check a render)' % side); continue
    a, o, faces, c = found[side]
    mats = {o.material_slots[o.data.polygons[i].material_index].material for i in faces}
    print('MIRROR %s: %s, %d faces, %.3f m2 at (%.2f, %.2f, %.2f), material(s) %s %s' % (side, o.name, len(faces), a, *c,
          [m.name for m in mats if m], ['preset ' + str(m.get('hpr_preset')) for m in mats if m]))
if '--assign' in flags and found:
    mm = next((m for m in bpy.data.materials if m.get('hpr_preset') == 'mirror'), None)
    if mm is None:
        mm = bpy.data.materials.new(H.new_hex_id())
        sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['mirror', mm.name]
        runpy.run_path(os.path.join(H.HERE, 'apply_preset.py'), run_name='__main__')
        mm = next(m for m in bpy.data.materials if m.get('hpr_preset') == 'mirror')
    for side, (a, o, faces, c) in found.items():
        if mm.name not in [s.name for s in o.material_slots]: o.data.materials.append(mm)
        mi = [s.name for s in o.material_slots].index(mm.name)
        for i in faces: o.data.polygons[i].material_index = mi
        print('FIX mirror %s: %d faces -> %s (mirror preset)' % (side, len(faces), mm.name))
    H.save(flags)
