"""Put the One:1's gameplay cameras (VEH_172279: 4B_41_10_00 main, 4C_41_10_00 second) into any car's MS bundle, in place:
the car's own two camera GIs (type BCE61A30) keep their IDs; content = One:1 file with the self-ID at 0x1C patched.
usage: python -I swap_one1_cams.py <car_MS.BIN> <one1_GenesysInstance_dir> <out_dir>"""
import os, sys, shutil, types, struct
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
src = open(p, encoding='utf-8').read(); m = types.ModuleType('bpu'); exec(compile(src, p, 'exec'), m.__dict__)
ms_bin, one1_gi, outdir = sys.argv[1:4]
name = os.path.splitext(os.path.basename(ms_bin))[0]
os.makedirs(outdir, exist_ok=True)
work = os.path.join(outdir, '_work')
if os.path.exists(work): shutil.rmtree(work)
os.makedirs(work)
assert m.unpack_bundle_hp(ms_bin, work, 'hpr', 'IDs_' + name) == 0
gdir = os.path.join(work, 'GenesysInstance')
cams = []
for f in sorted(os.listdir(gdir)):
    b = open(os.path.join(gdir, f), 'rb').read()
    if b[0x18:0x1C] == bytes.fromhex('BCE61A30'): cams.append((f, b))
assert len(cams) == 2, [c[0] for c in cams]
one1 = {k: open(os.path.join(one1_gi, k + '.dat'), 'rb').read() for k in ('4B_41_10_00', '4C_41_10_00')}
def same_as(b, ref):   # identical apart from the self-ID
    return len(b) == len(ref) and b[:0x1C] == ref[:0x1C] and b[0x20:] == ref[0x20:]
second = [f for f, b in cams if same_as(b, one1['4C_41_10_00'])]
assert len(second) == 1, 'cannot tell main from second camera: %s' % [c[0] for c in cams]   # the second camera is a shared stock one
for f, b in cams:
    main = f != second[0]; is_main = lambda _b: main
    srcb = bytearray(one1['4B_41_10_00'] if main else one1['4C_41_10_00'])
    assert len(srcb) == len(b), (f, len(srcb), len(b))
    srcb[0x1C:0x20] = b[0x1C:0x20]
    diff = [hex(i) for i in range(0, len(b), 4) if srcb[i:i + 4] != b[i:i + 4]]
    open(os.path.join(gdir, f), 'wb').write(srcb)
    print('CAM %s (%s) <- One:1 %s, changed words %s' % (f, 'main' if is_main(b) else 'second', '4B_41' if is_main(b) else '4C_41', diff))
print('PACK', m.pack_bundle_hp(os.path.join(work, 'IDs_' + name), outdir, name, 'hpr'))
out = os.path.join(outdir, name)
if os.path.exists(out + '.BIN'): os.remove(out + '.BIN')
os.rename(out, out + '.BIN'); shutil.rmtree(work)
print('DONE', out + '.BIN', os.path.getsize(out + '.BIN'))
