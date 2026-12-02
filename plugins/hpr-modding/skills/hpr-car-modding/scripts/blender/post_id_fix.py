"""MANDATORY after every ID pass, before export (in place). The ID pass breaks two things every time.
Usage: blender -b <ID save>.blend --python post_id_fix.py -- --reference <ref_slot.blend> [--steer-bone Sensor_XXX] [--save]
1. Game-library texture names come back byte-reversed (89_20_8C_6D -> 6D_8C_20_89): the exporter can't find them and the
   textures go missing in game. Renamed back and pointed at the game library.
2. The steering bone is reset to the stock position (the wheel spins around a far pivot): moved back to the wheel centre,
   and the driver re-placed (place_driver.py).
3. Effects: reports roots/copies so you can compare with before the ID pass. Back up first."""
import bpy, os, sys, runpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
fixed = 0
for im in bpy.data.images:
    if not im.get('is_shared_asset'): continue
    base = im.name.split('.')[0]
    if os.path.exists(H.lib_path(base)): continue
    rev = '_'.join(reversed(base.split('_')))
    if os.path.exists(H.lib_path(rev)):
        im.name = rev; im.filepath = H.lib_path(rev); fixed += 1; print('FIX library texture %s -> %s' % (base, rev))
    else:
        print('ERR library texture %s not in the game library (nor reversed)' % base)
print('POSTID library textures fixed: %d' % fixed)
eff = H.sub('_Effects')
if eff:
    roots = [o for o in eff.objects if o.parent is None]; copies = [o for o in eff.objects if o.parent is not None]
    print('POSTID effects: %d roots, %d copies (compare with the count before the ID pass)' % (len(roots), len(copies)))
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [a for a in H.sys_argv() if a != '--save']
try:
    runpy.run_path(os.path.join(H.HERE, 'place_driver.py'), run_name='__main__')
except SystemExit as e:
    print('ERR steering/driver not fixed:', e)
H.save(flags)
