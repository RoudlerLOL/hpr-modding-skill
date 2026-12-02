"""Release checks on an unpacked Chiron MS bundle against the unpacked vanilla Veyron. -- <unpacked> <donor_unpacked>
Effects (roots/copies per EffectId, boost 577179), Model slot/LOD layouts, wing track rows, engine/aero fields, cameras, entry counts."""
import os, sys, struct, collections
d, v = sys.argv[1:3]
def effects(u):
    gs = os.path.join(u, 'GraphicsSpec'); f = next(x for x in os.listdir(gs) if x.endswith('_1.dat')); b = open(os.path.join(gs, f), 'rb').read()
    n = struct.unpack_from('<I', b, 0x30)[0]; pid, ptab = struct.unpack_from('<QQ', b, 0x38)
    ids = struct.unpack_from('<%dI' % n, b, pid); out = collections.Counter(); roots = collections.Counter()
    for i in range(n):
        cnt = struct.unpack_from('<Q', b, ptab + 0x18 * i)[0]; out[ids[i]] += cnt; roots[ids[i]] += 1
    return n, sum(out.values()), out, roots
def models(u):
    md = os.path.join(u, 'Model'); return sorted((b[0x22], b[0x24]) for b in (open(os.path.join(md, f), 'rb').read() for f in os.listdir(md)))
def count(u): return sum(len(os.listdir(os.path.join(u, t))) for t in os.listdir(u) if os.path.isdir(os.path.join(u, t)))
n, c, e, r = effects(d); vn, vc, ve, vr = effects(v)
print('CHECK effects: ours %d roots / %d copies | vanilla %d / %d' % (n, c, vn, vc))
for k in sorted(set(e) | set(ve)):
    if e[k] != ve[k] or r[k] != vr[k]: print('   EffectId %-7d ours %d roots %d copies | vanilla %d roots %d copies' % (k, r[k], e[k], vr[k], ve[k]))
missing = [k for k in ve if k not in e]; print('CHECK effect ids missing vs vanilla:', missing)
print('CHECK boost 577179: %d roots, %d copies' % (r[577179], e[577179]))
print('CHECK model (slots, lods): ours %s | vanilla %s | same %s' % (models(d), models(v), models(d) == models(v)))
print('CHECK entries: ours %d, vanilla %d' % (count(d), count(v)))
a = open(os.path.join(d, 'AnimationList', '95_3E_04_00.dat'), 'rb').read()
for i in range(5):                                   # per clip via its bone map: lift bone (1) first/last key, other bones' max |move|
    c = struct.unpack_from('<Q', a, 0x120 + 8 * i)[0]; keys, nb, nt, _ = struct.unpack_from('<4I', a, c); ds = c + 0x30 + (keys + 3) * 16
    mp = list(a[ds + (keys * nt + nb) * 16: ds + (keys * nt + nb) * 16 + nb]); lt = mp[1]
    row = lambda k, t: struct.unpack_from('<4f', a, ds + (k * nt + t) * 16)
    others = max(abs(v) for k in range(keys) for t in range(nt) if t != lt for v in row(k, t))
    print('CHECK wing clip %d: lift bone (up, fwd) first %s last %s | other bones max %.3f' % (i, [round(v, 3) for v in row(0, lt)[1:3]], [round(v, 3) for v in row(keys - 1, lt)[1:3]], others))
pal = open(os.path.join(d, 'GenesysInstance', 'C0_45_04_00.dat'), 'rb').read()
print('CHECK palette count', struct.unpack_from('<II', pal, 0x38))
for k in ('86_1E_0C_00', 'C9_45_04_00', '1C_46_04_00', '14_46_04_00'):
    pb = open(os.path.join(d, 'GenesysInstance', k + '.dat'), 'rb').read()
    s = lambda x: round(255 * (12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055))
    print('CHECK paint %s face sRGB %s' % (k, [s(x) for x in struct.unpack_from('<3f', pb, 0x40)]))
g = os.path.join(d, 'GenesysInstance'); b = open(os.path.join(g, 'A7_CD_01_00.dat'), 'rb').read()
pc = struct.unpack_from('<I', b, 0x90)[0]; dp = struct.unpack_from('<I', b, pc + 0x10)[0]
print('CHECK engine curve %s, top speed field %.0f' % ([round(x, 1) for x in struct.unpack_from('<9f', b, dp)], struct.unpack_from('<f', b, 0xB0)[0]))
print('CHECK aero speed field %.1f' % struct.unpack_from('<f', open(os.path.join(g, 'A6_CD_01_00.dat'), 'rb').read(), 0x58)[0])
cams = [f for f in os.listdir(g) if open(os.path.join(g, f), 'rb').read()[0x18:0x1C] == bytes.fromhex('BCE61A30')]
print('CHECK cameras', cams)
