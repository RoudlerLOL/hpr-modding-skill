"""Finish and export automatically: audit -> ID pass -> post-ID fixes -> audit -> save -> export. A human checks afterwards.
Usage: blender -b <Car>_<slot>_build.blend --python finish_and_export.py -- --reference <ref_slot.blend> [--tyres stock|own] [--plate yes|no] [--out <folder>]
Needs DGIorio's Criterion modding helpers (ID pass) and the HPR exporter add-on.
1. audit_build.py must PASS, else it stops and prints what to fix (nothing is changed).
2. Saves <name>_preID.blend (backup), runs the Criterion helper's "Generate resource IDs - NFS HP/MW" (the ID pass).
3. post_id_fix.py: byte-reversed library texture names back, steering bone back on the wheel, driver re-placed.
4. audit_build.py again on the ID'd file; stops if it fails.
5. Saves <name>_IDs.blend, renames an existing export folder to export_old_N, exports VEH_<slot>_MS into <out>
   (default: the car's folder\\export). Runs 6-7 minutes: start it in the background. Then the release script / human check."""
import bpy, os, sys, runpy, importlib, io, contextlib, addon_utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
argv0 = sys.argv[:]; base = argv0[:argv0.index('--') + 1]
ref = flags.get('--reference')
if not isinstance(ref, str): raise SystemExit('ERR pass --reference <ref_slot.blend>')
extra = ['--reference', ref] + [x for k in ('--tyres', '--plate') if isinstance(flags.get(k), str) for x in (k, flags[k])]

def audit(stage):
    sys.argv = base + extra; buf = io.StringIO(); code = 0
    try:
        with contextlib.redirect_stdout(buf): runpy.run_path(os.path.join(H.HERE, 'audit_build.py'), run_name='__main__')
    except SystemExit as e:
        code = e.code or 0
    sys.argv = argv0
    lines = [l for l in buf.getvalue().splitlines() if l.startswith(('FAIL', 'AUDIT'))]
    for l in lines: print('FIN [%s] %s' % (stage, l))
    if code: raise SystemExit('FIN stopped: the audit failed at stage "%s" - fix the FAIL lines above, nothing was exported' % stage)

audit('before ID pass')
path = bpy.data.filepath; stem = os.path.splitext(path)[0]
H.save_clean(stem + '_preID.blend', copy=True); print('FIN backup', stem + '_preID.blend')

try:
    cmh = importlib.import_module('criterion_modding_helpers')
except ImportError:
    sys.path.insert(0, H.ADDONS); cmh = importlib.import_module('criterion_modding_helpers')
print('FIN ID pass:', cmh.nfs_convert_to_crc(True, True))

sys.argv = base + ['--reference', ref]
try:
    runpy.run_path(os.path.join(H.HERE, 'post_id_fix.py'), run_name='__main__')
finally:
    sys.argv = argv0
audit('after ID pass')
sys.argv = base; _code = 0
try:
    runpy.run_path(os.path.join(H.HERE, 'check_export.py'), run_name='__main__')
except SystemExit as e:
    _code = e.code or 0
sys.argv = argv0
if _code: raise SystemExit('FIN stopped: the exporter probe found zeroed UV channels (EXP FAIL lines) - nothing was exported')

ids_path = stem + '_IDs.blend'
H.save_clean(ids_path); print('FIN saved', ids_path)
out = flags['--out'] if isinstance(flags.get('--out'), str) else os.path.join(os.path.dirname(path), 'export')
if os.path.exists(out):
    n = 1
    while os.path.exists('%s_old_%d' % (out, n)): n += 1
    os.rename(out, '%s_old_%d' % (out, n)); print('FIN old export folder ->', '%s_old_%d' % (out, n))
os.makedirs(out)
for mod in ('export_hpr_models',):
    try: addon_utils.enable(mod, default_set=False)
    except Exception as e: print('WARN could not enable', mod, e)
r = bpy.ops.export_nfshpr.data(filepath=out + os.sep, pack_bundle_file=True)
print('FIN EXPORT', r, '->', out)
if 'FINISHED' not in r: raise SystemExit('FIN export did not finish: read the exporter messages above')
print('FIN done. Next: the release script (stats, camera, gearbox cap), then the human check in game.')
