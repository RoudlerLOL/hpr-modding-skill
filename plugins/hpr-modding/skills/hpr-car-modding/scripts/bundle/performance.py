"""Read or change a car's performance in its MS bundle: acceleration (torque), redline, top speed, handling. Nothing is added.
Usage:
  python -I performance.py show <VEH_slot_MS.BIN>
  python -I performance.py set  <in VEH_slot_MS.BIN> <out folder> [--torque-scale 1.3 | --power-to-weight NEW_HP/NEW_KG STOCK_HP/STOCK_KG]
                                [--redline 7500] [--top 205] [--handling-from <donor VEH_x_MS.BIN>] [--no-gear-cap]
What each knob does (engine GI type 341E835F, aero 45B66DA3, gearbox 660EE8A4, as used on the Chiron/Regera/GT1 releases):
  acceleration  --torque-scale x  (or the real power-to-weight ratio vs the stock car): the 3 torque values of the engine curve x
  redline       --redline rpm     : the engine curve's redline point
  top speed     --top mph         : engine field 0xB0 = top, aero field 0x58 = top (a higher aero field lets the car run past it),
                                    and the gearbox is capped at top (gear_cap.py) unless --no-gear-cap - all three are needed
  handling      --handling-from   : the 12 handling GIs (handling, drift, brake, steering, aero, tyres, tyre F/R, handbrake, donut,
                                    body movement, hard driving) copied from a donor bundle, paired by type, own IDs kept; the donor's
                                    engine and gearbox are NOT copied. The donor must be unlocked (byte 0x08 = 01).
Writes <out folder>\\VEH_slot_MS.BIN (the input is never changed). Prints PERF lines before and after. Not tested in game until the user drives it."""
import os, sys, struct, shutil, types, subprocess, tempfile
from unittest import mock
sys.modules['bpy'] = mock.MagicMock()
PK = os.path.join(os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons'), 'bundle_packer_unpacker.py')
bpu = types.ModuleType('bpu'); exec(compile(open(PK, encoding='utf-8').read(), PK, 'exec'), bpu.__dict__)
HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE, AERO, GEARBOX = bytes.fromhex('341E835F'), bytes.fromhex('45B66DA3'), bytes.fromhex('660EE8A4')
# handling GI types (display form, as gi_types.py prints them) -> raw bytes at 0x18 are byte-reversed
HANDLING = ['DD53F8EF', '4577207A', 'D35C5F71', 'D92328E9', 'A36DB645', '9EF38A33', 'FC662E54', '3186FDE5', '44A98F6E', 'E8000E9A', '9126DF0A']
HRAW = {bytes.fromhex(h)[::-1]: h for h in HANDLING}

def unpack(b, d):
    name = os.path.splitext(os.path.basename(b))[0]
    data = bytearray(open(b, 'rb').read())
    if data[8] != 1: raise SystemExit('ERR %s is locked (byte 0x08 = %02X): unlock a copy first' % (b, data[8]))
    assert bpu.unpack_bundle_hp(b, d, 'hpr', 'IDs_' + name) == 0
    return name

def gis(d):
    g = os.path.join(d, 'GenesysInstance'); out = []
    for f in sorted(os.listdir(g)):
        b = open(os.path.join(g, f), 'rb').read()
        out.append((f[:-4], b[0x18:0x1C], os.path.join(g, f)))
    return out

def engine_curve(path):
    b = open(path, 'rb').read(); pc = struct.unpack_from('<I', b, 0x90)[0]; dp = struct.unpack_from('<I', b, pc + 0x10)[0]
    return list(struct.unpack_from('<9f', b, dp)), struct.unpack_from('<f', b, 0xB0)[0], dp

def show(d, tag):
    for gid, t, p in gis(d):
        if t == ENGINE:
            cv, top, _ = engine_curve(p)
            print('PERF %s engine %s: idle %.0f, redline %.0f rpm, torque %s, top speed %.0f mph' % (tag, gid, cv[3], cv[4], [round(x, 1) for x in cv[6:9]], top))
        elif t == AERO:
            print('PERF %s aero %s: speed field 0x58 = %.1f' % (tag, gid, struct.unpack_from('<f', open(p, 'rb').read(), 0x58)[0]))
        elif t in HRAW:
            print('PERF %s handling GI %s (%s)' % (tag, gid, HRAW[t]))

op = sys.argv[1] if len(sys.argv) > 1 else 'show'
args = sys.argv[2:]
flags = {args[i]: (args[i + 1] if i + 1 < len(args) and not args[i + 1].startswith('--') else True) for i in range(len(args)) if args[i].startswith('--')}
tmp = tempfile.mkdtemp(prefix='hpr_perf_')
try:
    if op == 'show':
        d = os.path.join(tmp, 'a'); unpack(args[0], d); show(d, 'now'); sys.exit(0)
    if op != 'set': raise SystemExit('ERR use show or set')
    src, outdir = args[0], args[1]
    d = os.path.join(tmp, 'a'); name = unpack(src, d); show(d, 'before')
    # handling FIRST (it includes the aero GI), then the engine / aero / gearbox values on top
    if isinstance(flags.get('--handling-from'), str):
        dd = os.path.join(tmp, 'donor'); unpack(flags['--handling-from'], dd)
        mine, theirs = gis(d), gis(dd)
        pairs, remap = [], {}
        for t in set(x[1] for x in mine):
            a = sorted([x for x in mine if x[1] == t]); b2 = sorted([x for x in theirs if x[1] == t])
            if len(a) == len(b2):
                for x, y in zip(a, b2):
                    if len(x[0]) >= 11 and len(y[0]) >= 11: remap[bytes.fromhex(y[0][:11].replace('_', ''))] = bytes.fromhex(x[0][:11].replace('_', ''))
                if t in HRAW: pairs += list(zip(a, b2))
        for (mid, t, mp), (did, _, dp2) in pairs:
            old = open(mp, 'rb').read(); new = bytearray(open(dp2, 'rb').read()); new[0x1C:0x20] = old[0x1C:0x20]
            for k in range(0x20, len(new) - 3, 4):
                w = bytes(new[k:k + 4])
                if w in remap: new[k:k + 4] = remap[w]
            open(mp, 'wb').write(new)
            print('PERF handling %s <- donor %s (%s)' % (mid, did, HRAW[t]))
        missing = [h for h in HANDLING if bytes.fromhex(h)[::-1] not in {p[0][1] for p in pairs}]
        if missing: print('WARN handling types not copied (count differs or absent): %s' % missing)
    eng = [p for gid, t, p in gis(d) if t == ENGINE]; aero = [p for gid, t, p in gis(d) if t == AERO]
    if len(eng) != 1: raise SystemExit('ERR expected one engine GI, found %d' % len(eng))
    b = bytearray(open(eng[0], 'rb').read()); cv, top0, dp = engine_curve(eng[0])
    scale = None
    if isinstance(flags.get('--torque-scale'), str): scale = float(flags['--torque-scale'])
    if isinstance(flags.get('--power-to-weight'), str):
        i = args.index('--power-to-weight'); new, stock = args[i + 1], args[i + 2]
        r = lambda s: float(s.split('/')[0]) / float(s.split('/')[1]); scale = r(new) / r(stock)
        print('PERF power-to-weight %s vs stock %s -> torque x%.3f' % (new, stock, scale))
    if scale: cv[6:9] = [round(x * scale, 1) for x in cv[6:9]]
    if isinstance(flags.get('--redline'), str):
        old_red = cv[4]; cv[4] = float(flags['--redline']); f = cv[4] / old_red
        # the gearbox shift points move WITH the redline (else gears map rpm on two scales and hunt 3-4-3)
        for gid, t2, gp in gis(d):
            if t2 != GEARBOX: continue
            gb = bytearray(open(gp, 'rb').read()); cnt = struct.unpack_from('<I', gb, 0x48)[0]; arr = struct.unpack_from('<I', gb, 0x40)[0]
            for j in range(1, cnt):
                p0 = struct.unpack_from('<I', gb, arr + 8 * j)[0] + 0x30; g = list(struct.unpack_from('<4f', gb, p0))
                if g[1] > 0: g[0] *= f; g[2] *= f if g[2] > 0 else 1; struct.pack_into('<4f', gb, p0, *g)
            open(gp, 'wb').write(gb); print('PERF gearbox shift points scaled x%.3f with the redline %.0f -> %.0f' % (f, old_red, cv[4]))
    struct.pack_into('<9f', b, dp, *cv)
    top = float(flags['--top']) if isinstance(flags.get('--top'), str) else None
    if top: struct.pack_into('<f', b, 0xB0, top)
    open(eng[0], 'wb').write(b)
    if top:
        for a in aero:
            ab = bytearray(open(a, 'rb').read()); struct.pack_into('<f', ab, 0x58, top); open(a, 'wb').write(ab)
    show(d, 'after')
    os.makedirs(outdir, exist_ok=True)
    print('PERF pack:', bpu.pack_bundle_hp(os.path.join(d, 'IDs_' + name), outdir, name, 'hpr'))
    out = os.path.join(outdir, name)
    if os.path.exists(out) and not out.upper().endswith('.BIN'):
        if os.path.exists(out + '.BIN'): os.remove(out + '.BIN')
        os.rename(out, out + '.BIN'); out += '.BIN'
    print('PERF wrote', out)
    if top and '--no-gear-cap' not in flags:
        log = os.path.join(outdir, 'gear_cap_log.txt')
        r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'gear_cap.py'), log, '--patch', out], capture_output=True, text=True)
        print('PERF gearbox capped at %.0f mph (gear_cap.py, log %s)%s' % (top, log, '' if r.returncode == 0 else ' - FAILED: ' + r.stderr[-300:]))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
