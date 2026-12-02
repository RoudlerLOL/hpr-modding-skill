"""Scan MS bundles: engine top speed (GI 341E835F, 0xB0, mph) vs aero speed field (GI 45B66DA3, 0x58). -- <out.txt> <bin>...
With --patch: set every aero field above the engine top speed down to it, repack, verify only the aero GI changed, replace the bundle
(backup <bin>.before_topspeed)."""
import os, sys, struct, shutil, types, hashlib
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
pp = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
m = types.ModuleType('bpu'); exec(compile(open(pp, encoding='utf-8').read(), pp, 'exec'), m.__dict__)
args = sys.argv[1:]; patch = '--patch' in args; args = [a for a in args if a != '--patch']
out, bins = args[0], args[1:]
work = os.path.join(os.path.dirname(out), 'ts_work'); os.makedirs(work, exist_ok=True)
log = open(out, 'a', encoding='utf-8')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); log.write(s + '\n')
def unpack(b, tag):
    d = bytearray(open(b, 'rb').read()); d[8:12] = struct.pack('<I', 1)
    tmp = os.path.join(work, tag + '.BIN'); open(tmp, 'wb').write(d)
    od = os.path.join(work, tag); shutil.rmtree(od, ignore_errors=True); os.makedirs(od)
    assert m.unpack_bundle_hp(tmp, od, 'hpr', 'IDs_' + tag) == 0; return od
def files(d): return {os.path.relpath(os.path.join(r, f), d): hashlib.md5(open(os.path.join(r, f), 'rb').read()).hexdigest() for r, _, fs in os.walk(d) for f in fs if not f.startswith('IDs_') and 'IDs_' not in os.path.relpath(r, d)}
for i, b in enumerate(bins):
    tag = 't%d' % i; od = unpack(b, tag); gi = os.path.join(od, 'GenesysInstance')
    top = None; aero = []
    for f in os.listdir(gi):
        x = open(os.path.join(gi, f), 'rb').read()
        if x[0x18:0x1C] == bytes.fromhex('341e835f'): top = struct.unpack_from('<f', x, 0xB0)[0]
        if x[0x18:0x1C] == bytes.fromhex('45B66DA3'): aero.append((f, struct.unpack_from('<f', x, 0x58)[0]))
    over = [a for a in aero if top is not None and a[1] > top + 0.5]
    P('SCAN', b, '| engine top', top, '| aero', aero, '| OVER' if over else '| ok')
    if not (patch and over): continue
    before = files(od)
    for f, v in over:
        fp = os.path.join(gi, f); x = bytearray(open(fp, 'rb').read()); struct.pack_into('<f', x, 0x58, top); open(fp, 'wb').write(x)
    ids = os.path.join(od, 'IDs_' + tag); name = os.path.splitext(os.path.basename(b))[0]
    stg = os.path.join(work, 'out_' + tag); shutil.rmtree(stg, ignore_errors=True); os.makedirs(stg)
    assert m.pack_bundle_hp(ids, stg, name, 'hpr') == 0
    newb = os.path.join(stg, name); chk = unpack(newb, tag + 'c')
    a_ = before; b_ = files(chk)
    changed = sorted(k for k in set(a_) | set(b_) if a_.get(k) != b_.get(k))
    assert changed == sorted(os.path.join('GenesysInstance', f) for f, _ in over), changed
    if not os.path.exists(b + '.before_topspeed'): shutil.copyfile(b, b + '.before_topspeed')
    shutil.copyfile(newb, b)
    P('PATCHED', b, ':', [(f, v, '->', top) for f, v in over], '| only those GI files differ; backup', b + '.before_topspeed')
log.close()

