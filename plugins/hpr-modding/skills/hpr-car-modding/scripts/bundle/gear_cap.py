"""Top-speed cap through the gearbox (user 2026-12-01: cars still reach ~270 mph; the Regera, whose one gear has max rpm = redline and
speed = its top speed, is capped correctly). Gearbox GI (type 660ee8a4): per gear (shift rpm, ratio, max rpm, speed field); speed = speed at
max rpm in that gear. Uncapped gears (max rpm 0 / speed 0 / speed > top, e.g. the last gear 0,0 or TVR's 1000) let the car run to the
game limit. For each bundle:
  k = speed x ratio / max rpm from the car's own highest valid gear (its real gearing);
  ratios are NEVER changed; last forward gear: max rpm = the box's shift-rpm level, speed = top; other uncapped gears get the same
  rpm level and a speed below top; then shift_safe(): speeds always rise and every upshift lands >= 15 % above the next
  gear's downshift rpm (no 3-4-3 hunting).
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
def shift_safe(G, fwd, P=print):
    """No gear hunting: gear speeds always rise (>= 3 %), and after every upshift (at max rpm of gear j) the rpm in gear j+1
    (= speed_j / speed_j+1 x max rpm_j+1) sits >= 15 % above gear j+1's downshift rpm. Repairs and reports what it changed."""
    for a, b in zip(fwd, fwd[1:]):
        if G[b][3] < G[a][3] * 1.03: P('SHIFT gear %d speed %.0f -> %.0f (was not above gear %d)' % (b, G[b][3], G[a][3] * 1.03, a)); G[b][3] = G[a][3] * 1.03
        after = G[a][3] / G[b][3] * G[b][2]
        if G[b][0] > after / 1.15: P('SHIFT gear %d downshift rpm %.0f -> %.0f (after the %d->%d upshift the rpm is %.0f)' % (b, G[b][0], after / 1.15, a, b, after)); G[b][0] = after / 1.15
    for a, b in zip(fwd, fwd[1:]):
        P('SHIFT check %d->%d: rpm after upshift %.0f, downshift at %.0f (margin %.0f%%)' % (a, b, G[a][3] / G[b][3] * G[b][2], G[b][0], (G[a][3] / G[b][3] * G[b][2] / max(G[b][0], 1) - 1) * 100))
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
        P('OK  ', binp, '| already capped: top %.0f, gears %s' % (top, before)); shift_safe([g[:] for g in G], fwd, P); continue
    # Cap WITHOUT touching any ratio (a changed ratio made 6th = 5th and the box hunted): the top gear's limit becomes
    # max rpm = the gearbox's own shift rpm level, speed = top; then make the whole box shift-safe (shift_safe below).
    lvl = max(G[j][2] for j in fwd if G[j][2] > 0)
    for j in fwd:
        if j == last:
            G[j][2] = lvl; G[j][3] = top
        elif G[j][2] <= 0 or G[j][3] <= 0 or G[j][3] > top + 0.5:
            G[j][2] = lvl; G[j][3] = min(top * 0.97, k * lvl / G[j][1])
    shift_safe(G, fwd, P)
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
