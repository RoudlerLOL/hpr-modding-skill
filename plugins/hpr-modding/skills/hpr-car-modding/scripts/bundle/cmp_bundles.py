"""Unpack exported + stock 383249 bundles; compare resource types, GenesysInstance files (stats/sound/vocab), and texture sizes."""
import os, sys, shutil, types, hashlib, collections, struct
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
src = open(p, encoding='utf-8').read(); m = types.ModuleType('bpu'); exec(compile(src, p, 'exec'), m.__dict__)
exp_bin, stock_bin, work = sys.argv[1], sys.argv[2], sys.argv[3]
dirs = {}
for tag, b in (('exp', exp_bin), ('stock', stock_bin)):
    d = os.path.join(work, tag)
    if os.path.exists(d): shutil.rmtree(d)
    os.makedirs(d)
    assert m.unpack_bundle_hp(b, d, 'hpr', 'IDs_' + tag) == 0
    dirs[tag] = d
def listing(d):
    out = {}
    for t in sorted(os.listdir(d)):
        td = os.path.join(d, t)
        if os.path.isdir(td): out[t] = {f: hashlib.md5(open(os.path.join(td, f), 'rb').read()).hexdigest() for f in os.listdir(td)}
    return out
E, S = listing(dirs['exp']), listing(dirs['stock'])
for t in sorted(set(E) | set(S)):
    print('TYPE %-22s exp %4d stock %4d' % (t, len(E.get(t, {})), len(S.get(t, {}))))
gi_e, gi_s = E.get('GenesysInstance', {}), S.get('GenesysInstance', {})
same = [f for f in gi_s if f in gi_e and gi_e[f] == gi_s[f]]
diff = [f for f in gi_s if f in gi_e and gi_e[f] != gi_s[f]]
print('GI same as stock %d, different %d, only-stock %d, only-exp %d' % (len(same), len(diff), len(set(gi_s) - set(gi_e)), len(set(gi_e) - set(gi_s))))
for f in diff[:20]: print('  GI DIFF', f)
for f in sorted(set(gi_s) - set(gi_e))[:20]: print('  GI ONLY STOCK', f)
for f in sorted(set(gi_e) - set(gi_s))[:20]: print('  GI ONLY EXP', f)
# texture sizes in export (raster headers) via DDS-converted files? report odd sizes from the export log instead
print('DIRS', dirs)
