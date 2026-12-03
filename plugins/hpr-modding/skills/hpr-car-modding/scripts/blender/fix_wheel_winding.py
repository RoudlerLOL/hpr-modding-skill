"""Mirrored wheels: give every right-side wheel mesh the same face winding as its left twin (in place).
Usage: blender -b <build.blend> --python fix_wheel_winding.py -- [--save]
Right wheel empties are often mirrored (negative scale / determinant): a rebuilt right tyre then shows its INSIDE in game
(Ford GT GTE test). Per right-side wheel mesh the signed world-space volume is compared with the mirrored left mesh of the
same materials; opposite sign -> normals flipped (shared mesh data is made single-user first, so the left is never touched).
Prints WIND lines. Check after with a backface-culled render from both sides."""
import bpy, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
n = 0
for r, twin in H.wheel_winding_mismatches():
    if r.data.users > 1: r.data = r.data.copy()
    r.data.flip_normals(); r.data.update(); n += 1
    print('WIND %s: winding opposite to its left twin %s -> flipped' % (r.name, twin.name))
print('WIND %d right-side wheel meshes flipped' % n)
H.save(flags)
