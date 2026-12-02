"""Unpack two MS bundles and list, per resource type, which same-named files differ (GenesysInstance: with type hash).
Usage: python -I diff_bundles.py <binA> <binB> <workdir>"""
import os, sys, shutil, types, hashlib
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
src = open(p, encoding='utf-8').read(); m = types.ModuleType('bpu'); exec(compile(src, p, 'exec'), m.__dict__)
a_bin, b_bin, work = sys.argv[1:4]
dirs = {}
for tag, b in (('A', a_bin), ('B', b_bin)):
    d = os.path.join(work, tag)
    if os.path.exists(d): shutil.rmtree(d)
    os.makedirs(d); assert m.unpack_bundle_hp(b, d, 'hpr', 'IDs_' + tag) == 0; dirs[tag] = d
def listing(d):
    return {t: {f: hashlib.md5(open(os.path.join(d, t, f), 'rb').read()).hexdigest() for f in os.listdir(os.path.join(d, t))}
            for t in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, t))}
A, B = listing(dirs['A']), listing(dirs['B'])
for t in sorted(set(A) | set(B)):
    a, b = A.get(t, {}), B.get(t, {})
    diff = sorted(f for f in a if f in b and a[f] != b[f])
    print('TYPE %-22s A %4d B %4d common %4d differ %4d onlyA %4d' % (t, len(a), len(b), len(set(a) & set(b)), len(diff), len(set(a) - set(b))))
    if t == 'GenesysInstance':
        for f in diff:
            raw = open(os.path.join(dirs['A'], t, f), 'rb').read()
            print('   GI differ', f, 'type', raw[0x18:0x1C][::-1].hex().upper(), 'size', len(raw))
