"""Give a car its slot's stock dialogue (VehicleVocabulary) set, without adding any entries.
Usage: fix_voc.py <car_unpacked> <stock_unpacked> <slot> <work_dir> <out_dir> <out_name>
Mode A (same tree shape): car-specific entries are replaced by the stock entries, under the stock IDs.
Mode B (different shape): car-specific entries keep their content but take stock IDs of the same type.
Then every link and the IDs table are updated, and the bundle is repacked."""
import os, sys, shutil, struct, types, re, io, contextlib
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
src = open(p, encoding='utf-8').read(); m = types.ModuleType('bpu'); exec(compile(src, p, 'exec'), m.__dict__)

car, stock, slot, work, outdir, outname = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]
H = lambda s: bytes.fromhex(s.replace('_', '')); N = lambda b: '_'.join('%02X' % x for x in b)
SID = N(struct.pack('<I', slot))


def imports(path):
    b = open(path, 'rb').read(); out = []; i = len(b) - 0x10
    while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack('<I', b[i + 8:i + 12])[0] & 0x80000000):
        out.append(N(b[i:i + 4])); i -= 0x10
    return out[::-1]


def defnames(d):
    gd = os.path.join(d, 'GenesysDefinition'); r = {}
    for f in os.listdir(gd):
        s = re.findall(rb'[A-Za-z][A-Za-z0-9_]{2,}', open(os.path.join(gd, f), 'rb').read()); r[f[:-4]] = s[0].decode() if s else '?'
    return r


def vocab(d):
    gi = os.path.join(d, 'GenesysInstance'); dn = defnames(d)
    for x in imports(os.path.join(gi, SID + '.dat')):
        xp = os.path.join(gi, x + '.dat')
        if x not in dn and os.path.exists(xp) and dn.get(imports(xp)[0]) == 'VehicleVocabulary':
            seen = []; todo = [x]
            while todo:
                y = todo.pop(0)
                if y in seen or y in dn or not os.path.exists(os.path.join(gi, y + '.dat')): continue
                seen.append(y); todo += imports(os.path.join(gi, y + '.dat'))
            return seen
    raise SystemExit('no vocabulary found')


ct, st = vocab(car), vocab(stock)
if ct[0] == st[0]:
    raise SystemExit('already uses its slot\'s dialogue set')
gi = os.path.join(car, 'GenesysInstance'); sgi = os.path.join(stock, 'GenesysInstance')
kind = lambda d, x: open(os.path.join(d, 'GenesysInstance', x + '.dat'), 'rb').read()[0x18:0x1C]
first_link = lambda d, x: (imports(os.path.join(d, 'GenesysInstance', x + '.dat')) + [None, None])[1]
have = set(f[:11] for t in os.listdir(car) if os.path.isdir(os.path.join(car, t)) for f in os.listdir(os.path.join(car, t)))

same_shape = len(ct) == len(st) and all(kind(car, a) == kind(stock, b) for a, b in zip(ct, st))
if same_shape:
    pairs = [(a, b) for a, b in zip(ct, st) if a != b]
    mode = 'A'
else:
    # Mode B: pair each car-specific entry with an unused stock-specific id of the same definition, preferring the same linked character
    cs = [x for x in ct if x not in st]; ss = [x for x in st if x not in ct]
    pairs = []; free = list(ss)
    for a in cs:
        cands = [b for b in free if kind(stock, b) == kind(car, a)]
        pref = [b for b in cands if first_link(stock, b) == first_link(car, a)]
        pick = (pref or cands or [None])[0]
        if pick is None: raise SystemExit('not enough stock ids of type for ' + a)
        pairs.append((a, pick)); free.remove(pick)
    mode = 'B'
for a, b in pairs:
    if b in have: raise SystemExit('stock id already present in car: ' + b)

if os.path.exists(work): shutil.rmtree(work)
shutil.copytree(car, work)
wgi = os.path.join(work, 'GenesysInstance')
mp = dict(pairs)
for a, b in pairs:
    if mode == 'A':
        shutil.copyfile(os.path.join(sgi, b + '.dat'), os.path.join(wgi, b + '.dat'))
    else:
        d = bytearray(open(os.path.join(wgi, a + '.dat'), 'rb').read()); d[0x1C:0x20] = H(b)
        open(os.path.join(wgi, b + '.dat'), 'wb').write(d)
    os.remove(os.path.join(wgi, a + '.dat'))
relinked = 0
for f in os.listdir(wgi):
    fp = os.path.join(wgi, f); d = bytearray(open(fp, 'rb').read()); i = len(d) - 0x10; ch = False
    while i >= 0 and d[i + 7] in (0, 1) and (struct.unpack('<I', d[i + 8:i + 12])[0] & 0x80000000):
        k = N(d[i:i + 4])
        if k in mp: d[i:i + 4] = H(mp[k]); ch = True; relinked += 1
        i -= 0x10
    if ch: open(fp, 'wb').write(d)
ids = [os.path.join(work, f) for f in os.listdir(work) if f.startswith('IDs')][0]
b = bytearray(open(ids, 'rb').read()); off = struct.unpack('<I', b[0x14:0x18])[0]; n = (len(b) - off) // 0x50; c = 0
for i in range(n):
    e = off + i * 0x50; k = N(b[e:e + 4])
    if k in mp and b[e + 4] == 0 and b[e + 6] == 0: b[e:e + 4] = H(mp[k]); c += 1
open(ids, 'wb').write(b)
assert c == len(pairs), 'table rename %d/%d' % (c, len(pairs))
os.makedirs(outdir, exist_ok=True)
with contextlib.redirect_stdout(io.StringIO()):
    st_pack = m.pack_bundle_hp(ids, outdir, outname, 'hpr')
shutil.rmtree(work)
print('mode %s | %d entries re-IDed (%s) | %d links updated | table %d entries, none added | pack %s' % (
    mode, len(pairs), 'stock dialogue' if mode == 'A' else 'own lines kept', relinked, n, st_pack))
