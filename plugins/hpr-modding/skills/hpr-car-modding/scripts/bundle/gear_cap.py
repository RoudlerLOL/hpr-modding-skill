"""Top-speed cap through the gearbox (user 2026-12-01: cars still reach ~270 mph; the Regera, whose one gear has max rpm = redline and
speed = its top speed, is capped correctly). Gearbox GI (type 660ee8a4): per gear (shift rpm, ratio, max rpm, speed field); speed = speed at
max rpm in that gear. Uncapped gears (max rpm 0 / speed 0 / speed > top, e.g. the last gear 0,0 or TVR's 1000) let the car run to the
game limit. For each bundle:
  k = speed x ratio / max rpm from the car's own highest valid gear (its real gearing);
  last forward gear: ratio = k x redline / top (kept below the previous gear), max rpm = redline, speed = top;
  any other uncapped forward gear: max rpm = redline, speed = min(top, k x redline / ratio).
Repacked, verified that only the gearbox GI differs, original backed up as <bin>.before_gearcap. -- <log.txt> [--patch] <bin>..."""
import os, sys, struct, shutil, types, hashlib
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
pp = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
m = types.ModuleType('bpu'); exec(compile(open(pp, encoding='utf-8').read(), pp, 'exec'), m.__dict__)
args = sys.argv[1:]; patch = '--patch' in args; args = [a for a in args if a != '--patch']; out, bins = args[0], args[1:]
work = os.path.join(os.path.dirname(out), 'gc_work'); os.makedirs(work, exist_ok=True); log = open(out, 'a', encoding='utf-8')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); log.write(s + '\n')
def unpack(b, tag):
    d = bytearray(open(b, 'rb').read()); d[8:12] = struct.pack('<I', 1)
    tmp = os.path.join(work, tag + '.BIN'); open(tmp, 'wb').write(d); od = os.path.join(work, tag); shutil.rmtree(od, ignore_errors=True); os.makedirs(od)
    assert m.unpack_bundle_hp(tmp, od, 'hpr', 'IDs_' + tag) == 0; return od
def files(d): return {os.path.relpath(os.path.join(r, f), d): hashlib.md5(open(os.path.join(r, f), 'rb').read()).hexdigest() for r, _, fs in os.walk(d) for f in fs if not f.startswith('IDs_') and 'IDs_' not in os.path.relpath(r, d)}
for i, binp in enumerate(bins):
    tag = 'c%d' % i; od = unpack(binp, tag); gi = os.path.join(od, 'GenesysInstance'); top = red = None; gbf = None
    for f in os.listdir(gi):
        x = open(os.path.join(gi, f), 'rb').read()
        if x[0x18:0x1C] == bytes.fromhex('341e835f'):
            top = struct.unpack_from('<f', x, 0xB0)[0]; pc = struct.unpack_from('<I', x, 0x90)[0]; dp = struct.unpack_from('<I', x, pc + 0x10)[0]; red = struct.unpack_from('<9f', x, dp)[4]
        if x[0x18:0x1C] == bytes.fromhex('660ee8a4'): gbf = f
    fp = os.path.join(gi, gbf); b = bytearray(open(fp, 'rb').read())
    cnt = struct.unpack_from('<I', b, 0x48)[0]; arr = struct.unpack_from('<I', b, 0x40)[0]
    ptrs = [struct.unpack_from('<I', b, arr + 8 * j)[0] for j in range(cnt)]
    assert all(struct.unpack_from('<I', b, p + 0x10)[0] == p + 0x30 for p in ptrs), 'gear struct layout'
    G = [list(struct.unpack_from('<4f', b, p + 0x30)) for p in ptrs]
    fwd = [j for j in range(1, cnt) if G[j][1] > 0]
    valid = [j for j in fwd if G[j][2] > 0 and 0 < G[j][3] <= top + 0.5]
    refj = max(valid, key=lambda j: G[j][3]); k = G[refj][3] * G[refj][1] / G[refj][2]
    before = [tuple(round(x, 3) for x in g) for g in G]
    last = fwd[-1]
    if G[last][2] > 0 and abs(G[last][3] - top) < 0.5 and all(G[j][2] > 0 and G[j][3] <= top + 0.5 for j in fwd):
        P('OK  ', binp, '| already capped: top %.0f, gears %s' % (top, before)); continue
    for j in fwd:
        if j == last:
            r = k * red / top
            if len(fwd) > 1: r = min(r, G[fwd[-2]][1] * 0.999)
            G[j][1] = r; G[j][2] = red; G[j][3] = top
        elif G[j][2] <= 0 or G[j][3] <= 0 or G[j][3] > top + 0.5:
            G[j][2] = red; G[j][3] = min(top, k * red / G[j][1])
    after = [tuple(round(x, 3) for x in g) for g in G]
    P('GEAR', binp, '| top %.0f redline %.0f k %.5f (ref gear %d) |' % (top, red, k, refj), ' '.join('g%d %s->%s' % (j, before[j][1:], after[j][1:]) for j in fwd if before[j] != after[j]))
    if not patch: continue
    pre = files(od)
    for j, p in enumerate(ptrs): struct.pack_into('<4f', b, p + 0x30, *G[j])
    open(fp, 'wb').write(b)
    name = os.path.splitext(os.path.basename(binp))[0]; stg = os.path.join(work, 'out_' + tag); shutil.rmtree(stg, ignore_errors=True); os.makedirs(stg)
    assert m.pack_bundle_hp(os.path.join(od, 'IDs_' + tag), stg, name, 'hpr') == 0
    newb = os.path.join(stg, name); chk = files(unpack(newb, tag + 'v'))
    changed = sorted(x for x in set(pre) | set(chk) if pre.get(x) != chk.get(x))
    assert changed == [os.path.join('GenesysInstance', gbf)], changed
    if not os.path.exists(binp + '.before_gearcap'): shutil.copyfile(binp, binp + '.before_gearcap')
    shutil.copyfile(newb, binp); P('PATCHED', binp, '| only', gbf, 'differs; backup .before_gearcap')
log.close()
