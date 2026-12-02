"""Post-export edits on the unpacked Chiron MS bundle (Veyron 118158 structure), in place, nothing added. -- <unpacked_dir> <mode> [args]
mode 'wing' [up]: Veyron wing AnimationList 95_3E_04_00 (5 clips x 3 bone tracks, translation rows (0, y, z, 0) in game space, 16 bytes).
   The wing-blade track (the largest one: rows with z = -1.2312 * y, up 0.188 / back 0.231 m at full deploy) becomes pure lift:
   (0, up * y / 0.1878, 0, 0). The Chiron SS wing rises straight up on its supports. The other two tracks drive bones with no weights in
   this build (only Sensor_003 and Sensor_011 are skinned), so they are left alone.
mode 'apollo' <apollo_unpacked>: the user's Apollo IE handling GIs over the Veyron's (handling only; run before 'accurate').
mode 'accurate': engine A7_CD_01_00 (Veyron shape): torque x1.49 (real Chiron SS power-to-weight 1578 hp / 1995 kg against the Veyron
   16.4's 1001 hp / 1888 kg), redline 6600 -> 6700 rpm, top speed field 0xB0 -> 273 (real 273 mph); aero speed field 0x58 at least 276."""
import os, sys, struct
d, mode = sys.argv[1:3]
gi = os.path.join(d, 'GenesysInstance')
if mode == 'wing2':
    # Rebuilt 2026-11-30 after the in-game test (wing rose too high and crept forward, worse under braking).
    # Veyron spoiler (behaviour type 15, 'Veyron_Spoiler'): 5 clips; per clip: header (keys, bones=12, tracks=3), data at
    # c + 0x30 + (keys + 3) * 16, rows (0, y, z, 0) key-major / track-minor, then 12 scale rows, then a 12-byte bone->track map
    # (the map differs per clip: clip 1 swaps tracks 0/1). Bone 1 = lift bone (parent of bone 3, which has no track and gets the
    # game's airbrake tilt). The wing is weighted to Sensor_001 (bone 1) now, so it only lifts.
    # Modelled on the vanilla Carrera GT (type 25): one bone, pure +y, no fore/aft, nothing else moving.
    # Here: bone 1 y = UP * t with t = vanilla bone-1 lift / 0.1878 (keeps the Veyron's per-state timing), z = 0; bones 2 and 4 = 0.
    UP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
    BACK = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    TOPF = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5        # top-speed (200 mph) height as a fraction of full
    f = os.path.join(d, 'AnimationList', '95_3E_04_00.dat'); b = bytearray(open(f, 'rb').read())
    for i in range(5):
        c = struct.unpack_from('<Q', b, 0x120 + 8 * i)[0]; keys, nb, nt, _ = struct.unpack_from('<4I', b, c)
        assert (nb, nt) == (12, 3), (hex(c), nb, nt)
        ds = c + 0x30 + (keys + 3) * 16; mp = list(b[ds + (keys * nt + nb) * 16: ds + (keys * nt + nb) * 16 + nb])
        assert all(struct.unpack_from('<4f', b, ds + (keys * nt + k) * 16) == (1.0, 1.0, 1.0, 1.0) for k in range(nb)), 'scale rows not where expected'
        assert mp[1] != 255 and sorted(x for x in mp if x != 255) == [0, 1, 2], mp
        lift = mp[1]; ts = []
        for k in range(keys):
            for t in range(nt):
                o = ds + (k * nt + t) * 16; x, y, z, w = struct.unpack_from('<4f', b, o); assert x == 0 and w == 0, (hex(o), x, w)
                if t == lift:
                    # user (round 2): straight up, and it stays fully up. Vanilla's top-speed state drops the wing to t ~0.26
                    # (the wing sat almost flat at 200 mph); anything at or above that is now full height. Rest (t = 0) unchanged.
                    # user's pick (option B render): BACK m rearward in proportion (game -z = Blender +y = rearward).
                    # user: lower at 200 mph, but not flat -> vanilla's top-speed state (t 0.26) maps to TOPF of full height;
                    # piecewise linear: 0 -> 0, 0.26 -> TOPF, 1 -> 1.
                    tv = max(0.0, min(1.0, y / 0.1878))
                    tt = tv / 0.26 * TOPF if tv <= 0.26 else TOPF + (tv - 0.26) / 0.74 * (1.0 - TOPF)
                    ts.append(round(tt, 3)); struct.pack_into('<4f', b, o, 0.0, UP * tt, -BACK * tt, 0.0)
                else:
                    struct.pack_into('<4f', b, o, 0.0, 0.0, 0.0, 0.0)
        print('POST wing2 clip %d: %d keys, lift bone track %d, t %s -> %s m, other bones zeroed' % (i, keys, lift, ts[0], [round(UP * x, 3) for x in (ts[0], ts[-1])]))
        # Rotation block (found in round 8): after the 12-byte bone map (padded to 16), keys x 12 packed u32 rotations, one per bone;
        # 0xDFF7FDFF = no rotation. Vanilla pitches the lift bone (bone 1: 0xDFF7FDFF -> 0xE9B7FDFF) and bones 2-4 in every clip:
        # that tilt lifted the wing higher than the track and swung the struts forward into the deck. All set to no rotation.
        rb = ds + (keys * nt + nb) * 16 + 16; changed = 0
        for j in range(keys * nb):
            if struct.unpack_from('<I', b, rb + 4 * j)[0] != 0xDFF7FDFF: struct.pack_into('<I', b, rb + 4 * j, 0xDFF7FDFF); changed += 1
        print('POST wing2 clip %d: rotation block @%s, %d rotation keys set to none' % (i, hex(rb), changed))
    open(f, 'wb').write(b)
elif mode == 'wing':
    UP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.188
    f = os.path.join(d, 'AnimationList', '95_3E_04_00.dat'); b = bytearray(open(f, 'rb').read())
    hits = []; other = 0
    for o in range(0x150, len(b) - 15, 16):
        x, y, z, w = struct.unpack_from('<4f', b, o)
        if x != 0.0 or w != 0.0 or not (0.0005 < y < 0.2): continue
        if abs(z + 1.2312 * y) < 0.0015:
            struct.pack_into('<4f', b, o, 0.0, UP * y / 0.1878, 0.0, 0.0); hits.append(round(y / 0.1878, 3))
        else: other += 1
    assert hits and max(hits) > 0.99, hits
    open(f, 'wb').write(b)
    print('POST wing track rows rewritten %d (t %.3f..%.3f) -> pure lift up to %.3f m, no rearward slide; other-track rows untouched %d' % (len(hits), min(hits), max(hits), UP, other))
elif mode == 'palette4':
    # User (2026-11-30): palette = Bugatti light blue, violet metallic, walnut metallic, silver metallic. Nothing added.
    # Palette C0_45_04_00: count at 0x38 (10) and 0x3C (8); scheme structs (0x60 each) from 0xb0, each linking body paint (+0x30)
    # and second paint (+0x40) through the link table. Paints (type 65BE08A6): linear RGB at 0x30 (edge) and 0x40 (face).
    #   light blue = vanilla 86_1E_0C_00 (the Veyron's own light blue metallic), unchanged
    #   violet     = host C9_45_04_00 (blue metallic: finish kept, colours replaced)
    #   walnut     = host 1C_46_04_00 (brown metallic: finish kept, colours replaced)
    #   silver     = vanilla 14_46_04_00 (silver metallic), unchanged
    # Second colour of every scheme = 1E_46_04_00 (vanilla black), so carbon/second-colour parts stay dark as in vanilla.
    H = lambda s: bytes.fromhex(s.replace('_', ''))
    s2l = lambda c: (c / 255.0 / 12.92) if c / 255.0 <= 0.04045 else ((c / 255.0 + 0.055) / 1.055) ** 2.4
    COL = {'C9_45_04_00': ((36, 14, 72), (98, 54, 158)),     # violet metallic: edge, face (sRGB)
           '1C_46_04_00': ((28, 15, 7), (102, 60, 34))}      # walnut metallic
    for k, (edge, face) in COL.items():
        f = os.path.join(gi, k + '.dat'); b = bytearray(open(f, 'rb').read())
        assert b[0x18:0x1C] == bytes.fromhex('a608be65'), k
        struct.pack_into('<4f', b, 0x30, *[s2l(c) for c in edge], 1.0); struct.pack_into('<4f', b, 0x40, *[s2l(c) for c in face], 1.0)
        open(f, 'wb').write(b); print('POST paint %s -> edge %s face %s (sRGB)' % (k, edge, face))
    SCHEMES = [('86_1E_0C_00', '1E_46_04_00'), ('C9_45_04_00', '1E_46_04_00'), ('1C_46_04_00', '1E_46_04_00'), ('14_46_04_00', '1E_46_04_00')]
    f = os.path.join(gi, 'C0_45_04_00.dat'); b = bytearray(open(f, 'rb').read())
    arr, n1, n2 = struct.unpack_from('<QII', b, 0x30); assert (arr, n1, n2) == (0x60, 10, 8), (arr, n1, n2)
    scheme_at = [struct.unpack_from('<Q', b, arr + 8 * i)[0] for i in range(n1)]
    links = {}; i = len(b) - 0x10
    while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack_from('<I', b, i + 8)[0] & 0x80000000):
        links[struct.unpack_from('<I', b, i + 8)[0] & 0x7FFFFFFF] = i; i -= 0x10
    for k, (body, second) in enumerate(SCHEMES):
        for off, pid in ((scheme_at[k] + 0x30, body), (scheme_at[k] + 0x40, second)):
            assert off in links, hex(off); b[links[off]:links[off] + 4] = H(pid)
    struct.pack_into('<II', b, 0x38, 4, 4)
    open(f, 'wb').write(b)
    # nothing else may use the retinted hosts
    for x in os.listdir(gi):
        if x[:11] in COL or x[:11] == 'C0_45_04_00': continue
        bb = open(os.path.join(gi, x), 'rb').read(); j = len(bb) - 0x10
        while j >= 0 and bb[j + 7] in (0, 1) and (struct.unpack_from('<I', bb, j + 8)[0] & 0x80000000):
            assert bb[j:j + 4] not in [H(c) for c in COL], ('host used elsewhere', x); j -= 0x10
    print('POST palette C0_45_04_00: 4 schemes %s (count 10/8 -> 4/4)' % SCHEMES)
elif mode == 'cgtlogic':
    # User (round 6): between 150-200 mph the wing went higher/forward; at 200 mph it sat where wanted. The Veyron spoiler logic
    # (VCAnimationBehaviour BB_51_04_00, type 0x0F 'Veyron_Spoiler', flag 0x50 = 1) mixes its 5 clips by speed. The vanilla Carrera GT
    # uses type 0x19 with deploy/retract speeds 60/60 at 0x48/0x4C, flag 0, and a single clip: one position at every speed.
    # Patch to that logic (same fields, nothing added); clip 0 of our AnimationList is the 0 -> full deploy built by 'wing2'.
    f = os.path.join(gi, 'BB_51_04_00.dat'); b = bytearray(open(f, 'rb').read())
    before = (struct.unpack_from('<II', b, 0x40), struct.unpack_from('<2f', b, 0x48), b[0x50])
    assert before == ((0x17, 0x0F), (0.0, 0.0), 1), before
    struct.pack_into('<I', b, 0x44, 0x19); struct.pack_into('<2f', b, 0x48, 60.0, 60.0); b[0x50] = 0
    open(f, 'wb').write(b)
    print('POST spoiler logic BB_51_04_00: type 0x0F (Veyron, speed-mixed clips) -> 0x19 (CGT single clip), deploy/retract 60/60 mph, flag 1 -> 0')
elif mode == 'apollo':
    # User (2026-11-30): the accurate version uses the handling of their Apollo IE mod (VEH 1065267). Handling only, as in the Regera
    # release: Apollo engine and gearbox are NOT copied (run 'accurate' after this for the real Chiron SS engine figures).
    # Veyron GI <- Apollo GI, paired by GI type (gi_types.py, 2026-11-30): handling, drift, brake, steering, aero, tyres, tyre F/R,
    # handbrake, donut, body movement, hard driving. Each keeps the Veyron self-ID; Apollo IDs inside are remapped to the Veyron's.
    apollo = sys.argv[3]; agi = os.path.join(apollo, 'GenesysInstance')
    H = lambda s: bytes.fromhex(s.replace('_', ''))
    APOLLO = {'A2_CD_01_00': '4E_41_10_00',   # DD53F8EF HandlingBehaviour
              'A3_CD_01_00': '4F_41_10_00',   # 4577207A DriftBehaviour
              'A4_CD_01_00': '50_41_10_00',   # D35C5F71 BrakeBehaviour
              'A5_CD_01_00': '51_41_10_00',   # D92328E9 SteeringBehaviour
              'A6_CD_01_00': '52_41_10_00',   # A36DB645 AerodynamicBehaviour
              'AA_CD_01_00': '55_41_10_00',   # 9EF38A33 Tyres
              'AB_CD_01_00': '57_41_10_00', 'AC_CD_01_00': '58_41_10_00',   # FC662E54 Tyre (front, rear)
              'AD_CD_01_00': '59_41_10_00',   # 3186FDE5 HandbrakeAbility
              'AE_CD_01_00': '5A_41_10_00',   # 44A98F6E DonutAbility
              'AF_CD_01_00': '5B_41_10_00',   # E8000E9A BodyMovementBehaviour
              'DF_CD_01_00': '5C_41_10_00'}   # 9126DF0A HardDrivingBehaviour
    REMAP = {H(a): H(v) for v, a in APOLLO.items()}
    REMAP[H('53_41_10_00')] = H('A7_CD_01_00'); REMAP[H('54_41_10_00')] = H('A8_CD_01_00'); REMAP[H('56_41_10_00')] = H('DA_CD_01_00')
    def imps(b):
        out = []; i = len(b) - 0x10
        while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack('<I', b[i + 8:i + 12])[0] & 0x80000000):
            out.append('_'.join('%02X' % x for x in b[i:i + 4])); i -= 0x10
        return out
    have = {f[:11] for t in os.listdir(d) if os.path.isdir(os.path.join(d, t)) for f in os.listdir(os.path.join(d, t))}
    src_have = {f[:11] for t in os.listdir(apollo) if os.path.isdir(os.path.join(apollo, t)) for f in os.listdir(os.path.join(apollo, t))}
    for v, a in APOLLO.items():
        fv = os.path.join(gi, v + '.dat'); old = open(fv, 'rb').read(); new = bytearray(open(os.path.join(agi, a + '.dat'), 'rb').read())
        assert old[0x18:0x1C] == new[0x18:0x1C], ('type mismatch', v, a)
        new[0x1C:0x20] = old[0x1C:0x20]
        hits = []
        for k in range(0x20, len(new) - 3, 4):
            w = bytes(new[k:k + 4])
            if w in REMAP: new[k:k + 4] = REMAP[w]; hits.append(hex(k))
        bad = [x for x in imps(new) if x not in have and x in src_have]   # an Apollo-specific entry we lack (shared globals are fine)
        assert not bad, ('unresolved imports', v, bad)
        open(fv, 'wb').write(new)
        print('POST %s <- Apollo %s (%d -> %d bytes) ids remapped at %s' % (v, a, len(old), len(new), hits))
elif mode == 'accurate':
    f = os.path.join(gi, 'A7_CD_01_00.dat'); b = bytearray(open(f, 'rb').read())
    pc = struct.unpack_from('<I', b, 0x90)[0]; dp = struct.unpack_from('<I', b, pc + 0x10)[0]
    cv = list(struct.unpack_from('<9f', b, dp)); before = cv[:]
    assert cv[3:9] == [1000.0, 6600.0, 3300.0, 1000.0, 1300.0, 1600.0], cv
    cv[4] = 6700.0; cv[6], cv[7], cv[8] = [round(t * 1.49, 1) for t in cv[6:9]]
    struct.pack_into('<9f', b, dp, *cv); old_top = struct.unpack_from('<f', b, 0xB0)[0]; struct.pack_into('<f', b, 0xB0, 273.0)
    open(f, 'wb').write(b)
    print('POST engine: curve %s -> %s, top speed field %.0f -> 273' % ([round(x, 1) for x in before], [round(x, 1) for x in cv], old_top))
    aero = [x for x in os.listdir(gi) if open(os.path.join(gi, x), 'rb').read()[0x18:0x1C] == bytes.fromhex('45B66DA3')]
    assert len(aero) == 1, aero
    fa = os.path.join(gi, aero[0]); a = bytearray(open(fa, 'rb').read()); old = struct.unpack_from('<f', a, 0x58)[0]
    struct.pack_into('<f', a, 0x58, max(old, 276.0)); open(fa, 'wb').write(a)
    print('POST aero %s speed field 0x58 %.1f -> %.1f' % (aero[0], old, struct.unpack_from('<f', a, 0x58)[0]))
else:
    raise SystemExit('unknown mode ' + mode)
