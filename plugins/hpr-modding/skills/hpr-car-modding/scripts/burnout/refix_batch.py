"""python -I refix_batch.py "<car.blend>|<slot>|<car folder>" ... : backup, reseat brakes, livery bake, re-export, verify, stage MS."""
import sys, os, subprocess, shutil, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpr_paths
BL = bpr_paths.blender(); S = os.path.dirname(os.path.abspath(__file__))
def bl(blend, script, *a):
    r = subprocess.run([BL, '-b'] + ([blend] if blend else []) + ['--python', os.path.join(S, script), '--'] + list(a), capture_output=True, text=True, errors='replace')
    o = r.stdout + r.stderr
    for l in o.splitlines():
        if re.match(r'^(BRK|BAKE|EXP RESULT|VER burnout)', l) or 'Traceback' in l or 'Error:' in l: print('  ', script, l[:160], flush=True)
    return o
for spec in sys.argv[1:]:
    blend, slot, d = spec.split('|')
    print('==', slot, blend, flush=True)
    shutil.copy(blend, os.path.join(d, 'backup_your_IDs', 'before_refix.blend'))
    bl(blend, 'reseat_brakes.py'); bl(blend, 'bake_cop_livery.py')
    ex = os.path.join(d, 'export_refix'); shutil.rmtree(ex, ignore_errors=True); os.makedirs(ex)
    bl(blend, 'export_only.py', ex)
    ms = glob.glob(os.path.join(ex, '**', 'VEH_%s_MS.BIN' % slot), recursive=True)[0]
    if 'burnout-or-wrap shaders: []' in bl(None, 'verify_export.py', ms):
        shutil.copy(ms, os.path.join(d, 'INSTALL_VEHICLES')); print('   STAGED', slot, flush=True)
    else: print('   VERIFY FAILED', slot, flush=True)
