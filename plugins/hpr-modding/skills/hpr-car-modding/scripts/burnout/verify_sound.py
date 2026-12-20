"""python -I verify_sound.py <packed.BIN> <vanilla_unpacked_dir> <modded_unpacked_dir> <tmp_dir>"""
import os, sys, subprocess, filecmp, shutil
packed, van, mod, tmp = sys.argv[1:5]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpr_paths
PACKER = bpr_paths.addon('bundle_packer_unpacker.py')
if os.path.exists(tmp): shutil.rmtree(tmp)
os.makedirs(tmp)
subprocess.run([sys.executable, '-I', PACKER, '-u', 'hpr', packed, tmp], capture_output=True, text=True)
def files(d):
    return {os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs if not f.startswith('IDs_')}
fv, fr = files(van), files(tmp)
bad = 0
if fv != fr: print('VERIFY resource list differs: missing', sorted(fv - fr), 'extra', sorted(fr - fv)); bad += 1
for f in sorted(fv & fr):
    ref = os.path.join(mod if f.startswith('Ginsu') else van, f)
    if not filecmp.cmp(ref, os.path.join(tmp, f), shallow=False): print('VERIFY content mismatch', f); bad += 1
print('VERIFY %s: %d resources, %d Ginsu replaced, %d other resources identical to vanilla, problems=%d' % (
    os.path.basename(packed), len(fr), sum(1 for f in fr if f.startswith('Ginsu')), sum(1 for f in fr if not f.startswith('Ginsu')), bad))
