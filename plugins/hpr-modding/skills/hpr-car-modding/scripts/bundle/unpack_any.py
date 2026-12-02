"""Unpack a bundle copy and list its resource types/files. Usage: python -I unpack_any.py <bundle> <outdir>"""
import os, sys, types, shutil
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
m = types.ModuleType('bpu'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), m.__dict__)
b, out = sys.argv[1:3]
if os.path.exists(out): shutil.rmtree(out)
os.makedirs(out)
print('UNPACK', m.unpack_bundle_hp(b, out, 'hpr', 'IDs_' + os.path.basename(b).split('.')[0]))
for t in sorted(os.listdir(out)):
    d = os.path.join(out, t)
    if os.path.isdir(d):
        fs = sorted(os.listdir(d)); print('TYPE', t, len(fs), fs[:12])
