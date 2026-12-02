"""Outward-facing fraction per wheel/caliper object (world space, area weighted), build blend."""
import bpy
from mathutils import Vector
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith('AGR_') or o.name.startswith('AGR_Body'): continue
    mw = o.matrix_world; neg = mw.determinant() < 0
    cs = [mw @ p.center for p in o.data.polygons]; c0 = sum(cs, Vector()) / len(cs)
    out = tot = 0.0; side_out = 0.0
    n3 = mw.to_3x3().inverted().transposed()
    for p, c in zip(o.data.polygons, cs):
        n = (n3 @ p.normal).normalized()
        if neg: n = -n      # Blender/the game flip winding under a negative-determinant transform
        a = p.area; tot += a
        if n.dot(c - c0) > 0: out += a
    print('FACING %-24s neg=%s outward=%.0f%%' % (o.name, neg, 100 * out / tot))
