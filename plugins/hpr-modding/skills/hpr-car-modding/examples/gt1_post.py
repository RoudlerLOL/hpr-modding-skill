"""Post-export edits on an unpacked 911 GT1 MS bundle (Porsche 959 1111341 structure), in place, nothing added. -- <unpacked_dir> <mode> [args]
mode 'apollo' <apollo_unpacked>: the user's Apollo IE handling GIs over the 959's, paired by GI type (engine/gearbox NOT copied) - the
   handling recipe the user liked on the Regera/Chiron/F1 GTR/TVR.
mode 'accurate' (user: REAL STATS, REAL TOP SPEED): engine 4D_F5_10_00 (959 shape 300/500/550, redline 7300, top 196) -> 1996 911 GT1
   Le Mans: torque x (592 hp / 1050 kg) / (444 hp / 1450 kg) = x1.841, redline 7600 (600 PS at 7200 rpm), top speed field 205 mph
   (330 km/h); aero field 0x58 >= 205.
mode 'palette_white': livery version, one colour like the F1 GTR / TVR: palette 09_F6_10_00 count 5 -> 1, entry 0 -> the 959's own white
   0C_F6_10_00 (the Le Mans car is white; the livery covers the paint anyway). Name = that paint's own."""
import os, sys, struct
d, mode = sys.argv[1:3]
gi = os.path.join(d, 'GenesysInstance')
H = lambda s: bytes.fromhex(s.replace('_', ''))
def links_of(b):
    links = {}; i = len(b) - 0x10
    while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack_from('<I', b, i + 8)[0] & 0x80000000):
        links[struct.unpack_from('<I', b, i + 8)[0] & 0x7FFFFFFF] = i; i -= 0x10
    return links
if mode == 'apollo':
    apollo = sys.argv[3]; agi = os.path.join(apollo, 'GenesysInstance')
    APOLLO = {'48_F5_10_00': '4E_41_10_00', '49_F5_10_00': '4F_41_10_00', '4A_F5_10_00': '50_41_10_00', '4B_F5_10_00': '51_41_10_00',
              '4C_F5_10_00': '52_41_10_00', '4F_F5_10_00': '55_41_10_00', '51_F5_10_00': '57_41_10_00', '52_F5_10_00': '58_41_10_00',
              '53_F5_10_00': '59_41_10_00', '54_F5_10_00': '5A_41_10_00', '55_F5_10_00': '5B_41_10_00', '56_F5_10_00': '5C_41_10_00'}
    REMAP = {H(a): H(v) for v, a in APOLLO.items()}
    REMAP[H('53_41_10_00')] = H('4D_F5_10_00'); REMAP[H('54_41_10_00')] = H('4E_F5_10_00'); REMAP[H('56_41_10_00')] = H('50_F5_10_00')
    have = {f[:11] for t in os.listdir(d) if os.path.isdir(os.path.join(d, t)) for f in os.listdir(os.path.join(d, t))}
    src_have = {f[:11] for t in os.listdir(apollo) if os.path.isdir(os.path.join(apollo, t)) for f in os.listdir(os.path.join(apollo, t))}
    for v, a in APOLLO.items():
        fv = os.path.join(gi, v + '.dat'); old = open(fv, 'rb').read(); new = bytearray(open(os.path.join(agi, a + '.dat'), 'rb').read())
        assert old[0x18:0x1C] == new[0x18:0x1C], ('type mismatch', v, a)
        new[0x1C:0x20] = old[0x1C:0x20]; hits = []
        for k in range(0x20, len(new) - 3, 4):
            w = bytes(new[k:k + 4])
            if w in REMAP: new[k:k + 4] = REMAP[w]; hits.append(hex(k))
        imps = ['_'.join('%02X' % x for x in new[i:i + 4]) for i in links_of(new).values()]
        bad = [x for x in imps if x not in have and x in src_have]; assert not bad, ('unresolved imports', v, bad)
        open(fv, 'wb').write(new); print('POST %s <- Apollo %s (%d -> %d bytes) ids remapped at %s' % (v, a, len(old), len(new), hits))
elif mode == 'accurate':
    f = os.path.join(gi, '4D_F5_10_00.dat'); b = bytearray(open(f, 'rb').read()); assert b[0x18:0x1C] == bytes.fromhex('341e835f')
    pc = struct.unpack_from('<I', b, 0x90)[0]; dp = struct.unpack_from('<I', b, pc + 0x10)[0]
    cv = list(struct.unpack_from('<9f', b, dp)); before = cv[:]
    assert [round(x, 1) for x in cv[3:9]] == [1500.0, 7300.0, 5000.0, 300.0, 500.0, 550.0], cv
    K = (592.0 / 1050.0) / (444.0 / 1450.0); TOP = 205.0; RED = 7600.0
    cv[5] = round(cv[5] * RED / cv[4], 1); cv[4] = RED; cv[6], cv[7], cv[8] = [round(t * K, 1) for t in cv[6:9]]
    struct.pack_into('<9f', b, dp, *cv); old_top = struct.unpack_from('<f', b, 0xB0)[0]; struct.pack_into('<f', b, 0xB0, TOP)
    open(f, 'wb').write(b)
    print('POST engine: torque x%.3f, curve %s -> %s, top speed field %.0f -> %.0f mph' % (K, [round(x, 1) for x in before], [round(x, 1) for x in cv], old_top, TOP))
    aero = [x for x in os.listdir(gi) if open(os.path.join(gi, x), 'rb').read()[0x18:0x1C] == bytes.fromhex('45B66DA3')]; assert len(aero) == 1
    fa = os.path.join(gi, aero[0]); a = bytearray(open(fa, 'rb').read()); old = struct.unpack_from('<f', a, 0x58)[0]
    struct.pack_into('<f', a, 0x58, max(old, TOP)); open(fa, 'wb').write(a)
    print('POST aero %s speed field 0x58 %.1f -> %.1f' % (aero[0], old, struct.unpack_from('<f', a, 0x58)[0]))
elif mode == 'palette_white':
    f = os.path.join(gi, '09_F6_10_00.dat'); b = bytearray(open(f, 'rb').read()); assert b[0x18:0x1C] == bytes.fromhex('f86a3ad3')
    assert struct.unpack_from('<QII', b, 0x40) == (0x50, 5, 16), struct.unpack_from('<QII', b, 0x40)
    L = links_of(b); old0 = '_'.join('%02X' % x for x in b[L[0x50]:L[0x50] + 4])
    b[L[0x50]:L[0x50] + 4] = H('0C_F6_10_00'); struct.pack_into('<I', b, 0x48, 1); open(f, 'wb').write(b)
    print('POST palette 09_F6_10_00: entry 0 %s -> 0C_F6_10_00 (959 white), count 5 -> 1' % old0)
else:
    raise SystemExit('unknown mode ' + mode)
