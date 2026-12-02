"""Rename one UI string in a copy of the English language bundle, same byte length (NUL-padded), then repack.
Usage: python -I lang_rename.py <0001.BNDL copy> <old> <new> <outdir>"""
import os, sys, types, shutil
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
m = types.ModuleType('bpu'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), m.__dict__)
src, old, new, outdir = sys.argv[1:5]
assert len(new) <= len(old)
os.makedirs(outdir, exist_ok=True)
raw = bytearray(open(src, 'rb').read()); plat = raw[8]; raw[8] = 1
tmp_in = os.path.join(outdir, '_in.BNDL'); open(tmp_in, 'wb').write(raw)
work = os.path.join(outdir, '_work')
if os.path.exists(work): shutil.rmtree(work)
os.makedirs(work)
assert m.unpack_bundle_hp(tmp_in, work, 'hpr', 'IDs_0001') == 0
ld = os.path.join(work, 'Language'); f = os.path.join(ld, os.listdir(ld)[0]); d = bytearray(open(f, 'rb').read())
o = (b'\x00\x00' + old.encode('utf-16-le') + b'\x00\x00')
i = d.find(o); assert i >= 0 and d.find(o, i + 1) < 0, 'string not found exactly once'
i += 2
d[i:i + 2 * len(old)] = new.encode('utf-16-le') + b'\x00\x00' * (len(old) - len(new))
open(f, 'wb').write(d)
print('LANG', repr(old), '->', repr(new), 'at', hex(i), 'size unchanged', len(d))
print('PACK', m.pack_bundle_hp(os.path.join(work, 'IDs_0001'), outdir, '0001', 'hpr'))
out = os.path.join(outdir, '0001')
b = bytearray(open(out, 'rb').read()); b[8] = plat; open(os.path.join(outdir, '0001.BNDL'), 'wb').write(b); os.remove(out)
shutil.rmtree(work); os.remove(tmp_in)
print('DONE', os.path.join(outdir, '0001.BNDL'), 'platform byte restored to %02X' % plat)
