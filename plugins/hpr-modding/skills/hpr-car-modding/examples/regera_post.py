"""Post-export edits on an unpacked Regera MS bundle (Carrera GT structure), all in place, nothing added. -- <unpacked_dir> <ccx_unpacked_dir> <mode>
mode 'wing'  : CGT wing AnimationList 9A_84_0A_00 translation track rescaled: up 0.094 -> 0.165 m (game +y), plus 0.060 m rearward
               (game -z = Blender +y) in proportion, so the wing rises from its deck indent to the model's raised pose.
mode 'stats' : CCX stock stat GIs copied over the CGT's matching GIs (same type, CGT self-ID kept, CCX IDs inside remapped to CGT IDs).
mode 'gear1' : Gearbox: gear count 6 -> 2 (N + 1st); 1st takes the top gear's values (ratio, rpm, speed field) = one forward gear.
mode 'sound' : CCX stock EngineSound content into the CGT EngineSound GI (pairs with the stock CCX EN/ENCMP bundles)."""
import os, sys, struct
d, ccx, mode = sys.argv[1:4]
gi = os.path.join(d, 'GenesysInstance'); cgi = os.path.join(ccx, 'GenesysInstance')
H = lambda s: bytes.fromhex(s.replace('_', ''))
# CGT GI <- CCX GI (same type; verified with gitype.py/gi_types.py)
STATS = {'A0_05_05_00': 'F0_CE_01_00',   # HandlingBehaviour
         'A1_05_05_00': 'F1_CE_01_00',   # DriftBehaviour
         'A2_05_05_00': 'F2_CE_01_00',   # BrakeBehaviour
         'A3_05_05_00': 'F3_CE_01_00',   # SteeringBehaviour
         'A4_05_05_00': 'F4_CE_01_00',   # AerodynamicBehaviour
         'A5_05_05_00': 'F5_CE_01_00',   # Engine
         'A6_05_05_00': 'F6_CE_01_00',   # Gearbox
         'A7_05_05_00': 'F7_CE_01_00',   # Tyres
         'A9_05_05_00': 'F9_CE_01_00', 'AA_05_05_00': 'FA_CE_01_00',   # Tyre (front, rear)
         'AB_05_05_00': 'FB_CE_01_00',   # HandbrakeAbility
         'AC_05_05_00': 'FC_CE_01_00',   # DonutAbility
         'AD_05_05_00': 'FD_CE_01_00',   # BodyMovementBehaviour
         'AE_05_05_00': 'FE_CE_01_00'}   # HardDrivingBehaviour
SOUND = {'36_1E_0A_00': '20_63_07_00'}  # EngineSound
REMAP = {H(c): H(g) for g, c in list(STATS.items()) + list(SOUND.items())}
REMAP.update({H(c): H(g) for g, c in (('9D_05_05_00', 'ED_CE_01_00'), ('9E_05_05_00', 'EE_CE_01_00'), ('9F_05_05_00', 'EF_CE_01_00'),
                                      ('A8_05_05_00', 'F8_CE_01_00'), ('88_05_05_00', 'DC_CE_01_00'))})
def copy_over(pairs, retype=False):
    for g, c in pairs.items():
        fg = os.path.join(gi, g + '.dat'); old = open(fg, 'rb').read(); new = bytearray(open(os.path.join(cgi, c + '.dat'), 'rb').read())
        assert retype or old[0x18:0x1C] == new[0x18:0x1C], ('type mismatch', g, c)
        new[0x1C:0x20] = old[0x1C:0x20]
        hits = []
        for k in range(0x20, len(new) - 3, 4):
            v = bytes(new[k:k + 4])
            if v in REMAP: new[k:k + 4] = REMAP[v]; hits.append(hex(k))
        open(fg, 'wb').write(new)
        imps = []; i = len(new) - 0x10
        while i >= 0 and new[i + 7] in (0, 1) and (struct.unpack('<I', new[i + 8:i + 12])[0] & 0x80000000):
            imps.append('_'.join('%02X' % x for x in new[i:i + 4])); i -= 0x10
        have = {f[:11] for t in os.listdir(d) if os.path.isdir(os.path.join(d, t)) for f in os.listdir(os.path.join(d, t))}
        lib = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC')
        src_have = {f[:11] for t in os.listdir(os.path.dirname(cgi)) if os.path.isdir(os.path.join(os.path.dirname(cgi), t)) for f in os.listdir(os.path.join(os.path.dirname(cgi), t))}
        bad = [x for x in imps if x not in have and x in src_have]      # a car-specific entry of the source that we lack (globals are fine)
        print('POST %s <- CCX %s (%d -> %d bytes) ids remapped at %s | imports %d, unresolved %s' % (g, c, len(old), len(new), hits, len(imps), bad))
        assert not bad, 'unresolved imports in ' + g
if mode == 'wing':
    f = os.path.join(d, 'AnimationList', '9A_84_0A_00.dat'); b = bytearray(open(f, 'rb').read())
    rows = []; UP = float(sys.argv[4]) if len(sys.argv) > 4 else 0.165
    for o in range(0x400, 0x730, 16):
        x, y, z, w = struct.unpack_from('<4f', b, o)
        assert x == 0 and z == 0 and w == 0 and 0 <= y <= 0.0945, (hex(o), x, y, z, w)
        t = y / 0.09403 if y else 0.0
        struct.pack_into('<4f', b, o, 0.0, UP * t, -0.060 * t, 0.0); rows.append(round(t, 3))
    open(f, 'wb').write(b)
    print('POST wing track: %d keys, t %s .. %s -> up %.3f m, back 0.060 m' % (len(rows), rows[0], rows[-1], UP))
elif mode == 'stats':
    copy_over(STATS)
elif mode == 'sound':
    copy_over(SOUND)
elif mode == 'accurate':
    # Real Regera: the user's Apollo IE handling set (accelerates and handles well, user's reference), the Apollo engine shape with real
    # Regera torque (2000 Nm peak, flat like its e-motors), 8250 rpm redline, 4100 rpm peak, top speed 255; aero speed field 258.
    apollo = sys.argv[4]; agi = os.path.join(apollo, 'GenesysInstance')
    # handling only (user, 2026-11-30): no Apollo engine or gearbox; run after 'stats' so engine/gearbox are the CCX's
    APOLLO = {'A0_05_05_00': '4E_41_10_00', 'A1_05_05_00': '4F_41_10_00', 'A2_05_05_00': '50_41_10_00', 'A3_05_05_00': '51_41_10_00',
              'A4_05_05_00': '52_41_10_00', 'A7_05_05_00': '55_41_10_00',
              'A9_05_05_00': '57_41_10_00', 'AA_05_05_00': '58_41_10_00', 'AB_05_05_00': '59_41_10_00', 'AC_05_05_00': '5A_41_10_00',
              'AD_05_05_00': '5B_41_10_00', 'AE_05_05_00': '5C_41_10_00'}
    REMAP.clear(); REMAP.update({H(a): H(g) for g, a in APOLLO.items()}); REMAP[H('56_41_10_00')] = H('A8_05_05_00')
    REMAP[H('53_41_10_00')] = H('A5_05_05_00'); REMAP[H('54_41_10_00')] = H('A6_05_05_00')   # links to the Apollo engine/gearbox -> ours
    cgi = agi; copy_over(APOLLO)
    f = os.path.join(gi, 'A5_05_05_00.dat'); b = bytearray(open(f, 'rb').read())
    pc = struct.unpack_from('<I', b, 0x90)[0]; dp = struct.unpack_from('<I', b, pc + 0x10)[0]
    cv = list(struct.unpack_from('<9f', b, dp)); before = cv[:]
    shape = [cv[6] / cv[8], cv[7] / cv[8], 1.0]
    cv[3], cv[4], cv[5] = 1000.0, 8250.0, 4100.0
    cv[6], cv[7], cv[8] = [round(2000.0 * s, 1) for s in shape]
    struct.pack_into('<9f', b, dp, *cv); old_top = struct.unpack_from('<f', b, 0xB0)[0]; struct.pack_into('<f', b, 0xB0, 255.0)
    open(f, 'wb').write(b)
    print('POST engine (CCX shape, real Regera torque/revs): curve %s -> %s, top speed field %.0f -> 255' % ([round(x, 1) for x in before], [round(x, 1) for x in cv], old_top))
    fa = os.path.join(gi, 'A4_05_05_00.dat'); a = bytearray(open(fa, 'rb').read()); old = struct.unpack_from('<f', a, 0x58)[0]
    struct.pack_into('<f', a, 0x58, max(old, 258.0)); open(fa, 'wb').write(a)
    print('POST aero speed field 0x58 %.1f -> %.1f' % (old, struct.unpack_from('<f', a, 0x58)[0]))
elif mode == 'colours':
    # CCX colours into the CGT palette slots, in place: each CGT paint (and its name entry + 3 text entries) takes the content of a CCX
    # paint tree under the CGT IDs; links remapped by tree position. 5 slots (+ the shared 44_55_13_00 untouched).
    def imps(b):
        out = []; i = len(b) - 0x10
        while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack('<I', b[i + 8:i + 12])[0] & 0x80000000):
            out.append('_'.join('%02X' % x for x in b[i:i + 4])); i -= 0x10
        return out[::-1]
    def chain(dd, paint):
        g_ = os.path.join(dd, 'GenesysInstance'); rd = lambda x: open(os.path.join(g_, x + '.dat'), 'rb').read()
        cd = imps(rd(paint))[2]; strs = [x for x in imps(rd(cd)) if os.path.exists(os.path.join(g_, x + '.dat'))]
        return [paint, cd] + strs
    PAIRS = [('0B_F3_06_00', 'CA_78_04_00'), ('E8_F4_06_00', 'C8_78_04_00'), ('13_F3_06_00', 'CE_78_04_00'),
             ('E4_F4_06_00', 'D0_78_04_00'), ('09_F3_06_00', 'BE_78_04_00')]       # red, orange, pearl white, silver, black
    ours = [chain(d, a) for a, _ in PAIRS]; theirs = [chain(ccx, b) for _, b in PAIRS]
    flat = [x for c in ours for x in c]; assert len(flat) == len(set(flat)), 'CGT colour entries are shared between colours'
    for c, t in zip(ours, theirs): assert len(c) == len(t) == 5, (c, t)
    REMAP.clear()
    for c, t in zip(ours, theirs):
        for x, y in zip(c, t): REMAP[H(y)] = H(x)
    for c, t in zip(ours, theirs): copy_over(dict(zip(c, t)))
elif mode == 'palette9':
    # The full CCX palette (9 colours + the shared one) in place, nothing added. Hosts = the CGT colour tree: 5 paints, 5 callout entries
    # (57146CE9) and 12 callout text entries (997917E0). The 57146CE9/997917E0 entries are police radio callouts (they link to
    # 'Officer_in_Car' lines), which the stock CGT already shares between colours. Layout: 9 CCX paints (real colour values), 3 CCX callout
    # groups (red / light / dark) shared by the paints, the CCX palette content under the CGT palette ID.
    def imps(b):
        out = []; i = len(b) - 0x10
        while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack('<I', b[i + 8:i + 12])[0] & 0x80000000):
            out.append('_'.join('%02X' % x for x in b[i:i + 4])); i -= 0x10
        return out[::-1]
    rd = lambda dd, x: open(os.path.join(dd, 'GenesysInstance', x + '.dat'), 'rb').read()
    PAL_OURS, PAL_CCX = 'B6_F2_06_00', 'BD_78_04_00'
    our_paints = [x for x in imps(rd(d, PAL_OURS)) if x != '44_55_13_00' and os.path.exists(os.path.join(gi, x + '.dat'))]
    ccx_paints = [x for x in imps(rd(ccx, PAL_CCX)) if x != '44_55_13_00' and os.path.exists(os.path.join(cgi, x + '.dat'))]
    our_cds = list(dict.fromkeys(imps(rd(d, p))[2] for p in our_paints))
    our_strs = list(dict.fromkeys(s for c in our_cds for s in imps(rd(d, c)) if s.endswith(('_0A_00', '_0B_00', '_0C_00')) and os.path.exists(os.path.join(gi, s + '.dat')) and rd(d, s)[0x18:0x1C] == bytes.fromhex('e0177999')))
    hosts = set(our_paints + our_cds + our_strs)
    # nothing outside the colour tree may use a host
    outside = []
    for t in os.listdir(d):
        q = os.path.join(d, t)
        if not os.path.isdir(q): continue
        for f in os.listdir(q):
            if f[:11] in hosts or f[:11] == PAL_OURS: continue
            for x in imps(open(os.path.join(q, f), 'rb').read()):
                if x in hosts: outside.append((f[:11], x))
    print('PAL ours: %d paints, %d callouts, %d callout texts | CCX: %d paints | used outside the colour tree: %s' % (
        len(our_paints), len(our_cds), len(our_strs), len(ccx_paints), outside))
    assert not outside and len(our_paints) == 5 and len(our_cds) == 5 and len(our_strs) == 12 and len(ccx_paints) == 9
    ccx_cd = {p: imps(rd(ccx, p))[2] for p in ccx_paints}
    names = {'CA_78_04_00': 'red', 'C8_78_04_00': 'orange', 'C4_78_04_00': 'yellow', 'CC_78_04_00': 'blue', 'C6_78_04_00': 'dark blue',
             'C0_78_04_00': 'green', 'D0_78_04_00': 'silver', 'CE_78_04_00': 'pearl white', 'BE_78_04_00': 'black'}
    GROUP = {'CA_78_04_00': 'CA_78_04_00', 'C8_78_04_00': 'CA_78_04_00',                                     # red callout
             'C4_78_04_00': 'D0_78_04_00', 'D0_78_04_00': 'D0_78_04_00', 'CE_78_04_00': 'D0_78_04_00',      # light callout
             'CC_78_04_00': 'BE_78_04_00', 'C6_78_04_00': 'BE_78_04_00', 'C0_78_04_00': 'BE_78_04_00', 'BE_78_04_00': 'BE_78_04_00'}  # dark
    leaders = ['CA_78_04_00', 'D0_78_04_00', 'BE_78_04_00']
    cd_hosts = our_cds[:3]; paint_hosts = our_paints + our_cds[3:] + our_strs[:2]; str_hosts = our_strs[2:]
    REMAP.clear(); pairs = {}
    for host, p in zip(paint_hosts, ccx_paints): pairs[host] = p
    for k, lead in enumerate(leaders):
        cd = ccx_cd[lead]; pairs[cd_hosts[k]] = cd
        texts = [s for s in imps(rd(ccx, cd)) if os.path.exists(os.path.join(cgi, s + '.dat')) and rd(ccx, s)[0x18:0x1C] == bytes.fromhex('e0177999')]
        assert len(texts) == 3, texts
        for j, s in enumerate(texts): pairs[str_hosts[3 * k + j]] = s
    for host, src in pairs.items(): REMAP[H(src)] = H(host)
    for p in ccx_paints: REMAP[H(ccx_cd[p])] = H(cd_hosts[leaders.index(GROUP[p])])     # every paint -> its group's callout
    REMAP[H(PAL_CCX)] = H(PAL_OURS)
    copy_over(pairs, retype=True)
    copy_over({PAL_OURS: PAL_CCX})
    for host, p in zip(paint_hosts, ccx_paints): print('PAL slot %-11s <- CCX %s (%s), callout group %s' % (host, p, names[p], names[GROUP[p]]))
elif mode == 'gear1':
    # Rebuild the Gearbox compactly: N, one forward gear, reverse (gear array 2, structs 0x40 each, link table rebuilt).
    # Layout learned from a working one-gear CCX mod (structure only; values are our own). Gear data = (shift rpm, ratio,
    # max rpm, speed field). Single ratio: the car's own gearing (speed ~ rpm / ratio) so that max rpm = target top speed.
    target = float(sys.argv[4])
    f = os.path.join(gi, 'A6_05_05_00.dat'); b = bytes(open(f, 'rb').read())
    cnt = struct.unpack_from('<I', b, 0x48)[0]; arr = struct.unpack_from('<I', b, 0x40)[0]; rev = struct.unpack_from('<I', b, 0x50)[0]
    ptrs = [struct.unpack_from('<I', b, arr + 8 * i)[0] for i in range(cnt)]
    for s_ in ptrs + [rev]: assert struct.unpack_from('<I', b, s_ + 0x10)[0] == s_ + 0x30, 'unexpected gear struct layout'
    vals = [struct.unpack_from('<4f', b, s_ + 0x30) for s_ in ptrs]
    print('POST gearbox before: %d bytes, count %d, gears (shift rpm, ratio, max rpm, speed) %s, final drive %.3f' % (
        len(b), cnt, [tuple(round(x, 3) for x in v) for v in vals], struct.unpack_from('<f', b, 0x30)[0]))
    fwd = [v for v in vals[1:] if v[1] > 0 and v[2] > 0 and v[3] > 0]
    ref = max(fwd, key=lambda v: v[3]); maxrpm = float(sys.argv[5]) if len(sys.argv) > 5 else max(v[2] for v in fwd)
    k = ref[3] * ref[1] / ref[2]                                   # speed x ratio / rpm, from the car's top real gear
    ratio = k * maxrpm / target
    one = (vals[1][0], ratio, maxrpm, target)
    def struct_at(src, dst):                                        # copy a gear struct header (0x30) + data (0x10) to dst
        h = bytearray(b[src:src + 0x40]); struct.pack_into('<I', h, 0x10, dst + 0x30); return bytes(h)
    out = bytearray(b[:0x60])
    struct.pack_into('<I', out, 0x40, 0x60); struct.pack_into('<I', out, 0x48, 2); struct.pack_into('<I', out, 0x50, 0xF0)
    out += struct.pack('<QQ', 0x70, 0xB0)
    out += struct_at(ptrs[0], 0x70)
    g1 = bytearray(struct_at(ptrs[1], 0xB0)); struct.pack_into('<4f', g1, 0x30, *one); out += g1
    out += struct_at(rev, 0xF0)
    tail = b[len(b) - 0x10 * (cnt + 2):]                            # link table: definition entry + one per struct (gears + reverse)
    first = tail[:0x10]; gear_ent = tail[0x10:0x18]
    assert first[:4] == gear_ent[:4] == bytes.fromhex('958a0100'), 'unexpected gearbox link table'
    out += first
    for off in (0x70, 0xB0, 0xF0): out += gear_ent + struct.pack('<II', off | 0x80000000, 0)
    open(f, 'wb').write(out)
    print('POST gearbox after: %d bytes, count 2 (N + one gear + R); one gear = shift %.0f, ratio %.3f, max rpm %.0f, speed %.0f (ref gear %s)' % (
        len(out), one[0], one[1], one[2], one[3], tuple(round(x, 3) for x in ref)))
