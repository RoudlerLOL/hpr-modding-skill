"""Repack an unpacked HPR bundle dir. Usage: python -I pack.py <unpacked_dir> <out_dir> <name, e.g. VEH_118492_MS>  -> <out_dir>\\<name>.BIN"""
import os, sys, types
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
m = types.ModuleType('bpu'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), m.__dict__)
d, out, name = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
ids = next(os.path.join(d, f) for f in os.listdir(d) if f.startswith('IDs'))
print('PACK', m.pack_bundle_hp(ids, out, name, 'hpr'))
o = os.path.join(out, name)
if os.path.exists(o + '.BIN'): os.remove(o + '.BIN')
os.rename(o, o + '.BIN'); print('PACKED', o + '.BIN', os.path.getsize(o + '.BIN'))
