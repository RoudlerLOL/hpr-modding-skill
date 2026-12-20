"""python -I batch_cars.py <out_root> <hpr_stock_dir> <slot>:<burnout name key>[:racer] ...
Full Burnout -> HPR port per car, no stops: find the Burnout car (CopCar variant, or the exact code with :racer), its wheel and
the base car's own engine; import donor+Burnout; auto-map vanilla materials by shader/position (missing roles from the stock
Charger Police 383641, also from <hpr_stock_dir>); build; wheel cut-outs, window frames, brake seating, glass check, livery step,
pack, IDs, export+verify, preview, sound+verify, stage.
<hpr_stock_dir> holds the TARGET slot's stock VEH_<slot>_MS/EN/ENCMP.BIN and VEH_383641_MS.BIN.
Paths: see bpr_paths.py (HPR_BLENDER, HPR_ADDONS_DIR, BURNOUT_DIR).
Per car folder: <out_root>/<slot>_<name>/ ; shared cache: <out_root>/_cache ; log: <out_root>/batch_log.txt"""
import sys, os, re, json, struct, subprocess, shutil, glob, zlib
ROOT, V, CARS = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpr_paths
BL = bpr_paths.blender(); PY = sys.executable
S = os.path.dirname(os.path.abspath(__file__))
W0 = os.path.join(ROOT, '_cache'); os.makedirs(W0, exist_ok=True)                 # Burnout lists + fallback donor, reused between runs
PACK = bpr_paths.addon('bundle_packer_unpacker.py')
G = bpr_paths.game()
assert os.path.isdir(V), 'hpr_stock_dir not found: ' + V
CHARGER = os.path.join(W0, 'donor_383641.blend')
if not os.path.exists(CHARGER):   # fallback materials for roles the target slot lacks: stock SCPD Charger Police, imported once
    subprocess.run([BL, '-b', '--python', os.path.join(S, 'import_donor.py'), '--', os.path.join(V, 'VEH_383641_MS.BIN'), CHARGER], capture_output=True)
    assert os.path.exists(CHARGER), 'could not import VEH_383641_MS.BIN from the stock folder'
CH_REFN = dict(PAINT='2E_D0_F1_D0', HEAD='64_A8_6F_66', TAIL='A0_28_FA_A0', WINDOW='53_58_65_A1', MIRROR='81_CE_AB_9C',
               CHROME='F9_E5_21_67', TEXTURED='9B_CE_17_45', PLASTIC='7A_48_CD_BB', DECAL='C7_9D_B9_55', INTERIOR='4E_36_CD_EB',
               TYRE='9A_C1_2B_51', RIM='1B_A2_13_BA', RIMALPHA='79_A5_A5_61', SIREN_RED='8A_85_E7_B2', SIREN_BLUE='35_01_D0_E0')
LOG = open(os.path.join(ROOT, 'batch_log.txt'), 'a')
def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s + '\n'); LOG.flush()
def run(args, tag, must=None):
    r = subprocess.run(args, capture_output=True, text=True, errors='replace')
    out = r.stdout + r.stderr
    keep = [l for l in out.splitlines() if re.match(r'^(BUILD (face|LM|Burnout|wheel|front|rear)|WHL|WIN|BRK|POST|BAKE|FX|RIDE|SIREN|LB|SYM|SPLIT|IDS \{|EXP RESULT|VER (burnout|paint)|SND (packed|note)|VERIFY|DONOR import)', l) or 'Traceback' in l or 'Error:' in l]
    for l in keep[:25]: log('   ', tag, l[:170])
    if must and not re.search(must, out): raise RuntimeError('%s failed:\n%s' % (tag, out[-3000:]))
    return out
def blender(blend, script, *a, tag='', must=None):
    return run([BL, '-b'] + ([blend] if blend else []) + ['--python', os.path.join(S, script), '--'] + list(a), tag or script, must)
def unpack(kind, f, d):
    if not os.path.isdir(d): run([PY, '-I', PACK, '-u', kind, f, d], 'unpack')
CH40 = ' -/0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_'
def dec(v):
    s = ''
    for _ in range(12): s = CH40[v % 40] + s; v //= 40
    return s.strip()

# ---- Burnout lookups (vehicle list, wheel list, engine index)
unpack('bp', os.path.join(G, r'VEHICLES\VEHICLELIST.BUNDLE'), os.path.join(W0, 'bp_vlist'))
unpack('bp', os.path.join(G, r'WHEELS\WHEELLIST.BUNDLE'), os.path.join(W0, 'bp_wlist'))
VL = open(max(glob.glob(os.path.join(W0, r'bp_vlist\**\*.dat'), recursive=True), key=os.path.getsize), 'rb').read()
WLD = open(max(glob.glob(os.path.join(W0, r'bp_wlist\**\*.dat'), recursive=True), key=os.path.getsize), 'rb').read()
VEH = []
for i in range(struct.unpack('<I', VL[:4])[0]):
    r = VL[0x10 + i * 0x108: 0x10 + (i + 1) * 0x108]
    VEH.append(dict(code=dec(struct.unpack('<Q', r[:8])[0]), parent=dec(struct.unpack('<Q', r[8:16])[0]),
                    wheel=r[0x10:0x30].split(b'\0')[0].decode('ascii', 'replace'), name=r[0x30:0x70].split(b'\0')[0].decode('ascii', 'replace')))
def wheel_file(name):
    i = WLD.lower().find(name.lower().encode() + b'\0')
    return os.path.join(G, 'WHEELS', 'WHE_%s_GR.BNDL' % dec(struct.unpack('<Q', WLD[i - 8:i])[0]))
ENG = {}
for f in glob.glob(os.path.join(G, r'ENGINES\*')):
    for m in set(re.findall(rb'[A-Z0-9_]{2,24}_E(?:NG|N|X)\b', open(f, 'rb').read())): ENG.setdefault(m.decode(), f)
def engine(prefix, kind):
    for k in ([prefix + '_ENG', prefix + '_EN'] if kind == 'EN' else [prefix + '_EX']):
        if k in ENG: return ENG[k]
    raise RuntimeError('no engine bundle for %s %s' % (prefix, kind))

# ---- material auto-mapping from the donor
def refn_for(D, blue_only):
    G_ = {k: v for k, v in D.items() if v['rt'] != 'WheelGraphicsSpec'}; Wh = {k: v for k, v in D.items() if v['rt'] == 'WheelGraphicsSpec'}
    def pick(pool, pred, side=0):
        c = [(v['faces'], k) for k, v in pool.items() if pred(v['shader']) and (side == 0 or (v['y'] < 0) == (side < 0))]
        return max(c)[1] if c else None
    lamp = lambda s: s == 'Vehicle_Opaque_Textured_NormalMapped_Reflective_Emissive_AO'
    R = dict(
        PAINT=pick(G_, lambda s: s == 'Vehicle_Opaque_PaintGloss_Textured_LightmappedLights_Livery') or pick(G_, lambda s: 'PaintGloss' in s and 'Livery' in s and 'Two' not in s),
        HEAD=pick(G_, lamp, -1) or pick(G_, lamp), TAIL=pick(G_, lamp, 1) or pick(G_, lamp),
        WINDOW=pick(G_, lambda s: s.startswith('Vehicle_Glass_Emissive_Coloured_Singlesided')),
        MIRROR=pick(G_, lambda s: s == 'Vehicle_Opaque_Reflective'),
        CHROME=pick(G_, lambda s: s == 'Vehicle_Opaque_Emissive_Reflective_AO'),
        TEXTURED=pick(G_, lambda s: s == 'Vehicle_Opaque_Textured_Normalmapped_AO'),
        PLASTIC=pick(G_, lambda s: s == 'Vehicle_Opaque_Emissive_AO'),
        DECAL=pick(G_, lambda s: s == 'Vehicle_1Bit_Textured_NormalMapped_Emissive_AO_Livery'),
        INTERIOR=pick(G_, lambda s: s == 'Vehicle_Opaque_Textured_Phong'),
        TYRE=pick(Wh, lambda s: s == 'Vehicle_Tyre'), RIM=pick(Wh, lambda s: s == 'Vehicle_Wheel_Opaque'),
        RIMALPHA=pick(Wh, lambda s: s == 'Vehicle_Wheel_1Bit_Alpha'))
    borrowed = []
    for k in list(R):
        if R[k] is None: R[k] = CH_REFN[k]; borrowed.append(k)
    return R, borrowed

for spec in CARS:
    slot, key, *flags = spec.split(':')
    if {'red','blue'}.intersection(flags): raise ValueError('Preserve source sirens. Remove colour overrides.')
    blue_only = False
    racer = 'racer' in flags   # key = exact Burnout code; livery split instead of the cop steps
    try:
        if racer:
            cop = next(v for v in VEH if v['code'] == key.upper())
            base = cop
            if not glob.glob(os.path.join(G, 'VEHICLES', 'VEH_%s_AT.BIN' % cop['code'])): base = next(v for v in VEH if v['code'] == cop['parent'])
        else:
            cop = next(v for v in VEH if key.upper() in v['name'].upper() and 'COPCAR' in v['name'].upper())
            base = next(v for v in VEH if v['code'] == cop['parent'])
        D = os.path.join(ROOT, '%s_%s' % (slot, re.sub(r'\W+', '', key.title()))); Wd = os.path.join(D, 'work'); os.makedirs(Wd, exist_ok=True)
        for sub in ('backup_your_IDs', 'export', 'INSTALL_VEHICLES'): os.makedirs(os.path.join(D, sub), exist_ok=True)
        log('== %s %s -> slot %s | cop %s base %s wheel %s' % (cop['name'], 'blue-only' if blue_only else '', slot, cop['code'], base['code'], cop['wheel']))
        whe = wheel_file(cop['wheel'])
        # engine = base car's own (cop variants often point at a generic engine)
        unpack('bp', os.path.join(G, 'VEHICLES', 'VEH_%s_AT.BIN' % base['code']), os.path.join(Wd, 'at_base'))
        names = set()
        for f in glob.glob(os.path.join(Wd, r'at_base\**\*.dat'), recursive=True): names |= set(m.decode() for m in re.findall(rb'([A-Za-z0-9_]{2,24})_E[NX]', open(f, 'rb').read()))
        def first(kind):   # engine and exhaust can use different prefixes (Uberschall: CCX_E36_ENG + CCX_EX)
            for cand in sorted(names):
                try: return engine(cand, kind)
                except RuntimeError: pass
            raise RuntimeError('no %s bundle for any of %s' % (kind, sorted(names)))
        eng_en, eng_ex = first('EN'), first('EX'); pre = '/'.join(sorted(names))
        log('   engine', pre, os.path.basename(eng_en), os.path.basename(eng_ex), '| wheel file', os.path.basename(whe))
        donor = os.path.join(Wd, 'donor_%s.blend' % slot); bpr = os.path.join(Wd, 'bpr_%s.blend' % cop['code'])
        if not os.path.exists(donor): blender(None, 'import_donor.py', os.path.join(V, 'VEH_%s_MS.BIN' % slot), donor, must='DONOR saved')
        if not os.path.exists(bpr): blender(None, 'bpr_fresh_import.py', os.path.join(G, 'VEHICLES', 'VEH_%s_GR.BIN' % cop['code']), os.path.join(G, 'VEHICLES', 'VEH_%s_AT.BIN' % cop['code']), whe, bpr, must='IMP SAVED')
        blender(donor, 'q_donor.py', os.path.join(Wd, 'donor.json'), must='')
        blender(bpr, 'q_bpr.py', os.path.join(Wd, 'bpr.json'), must='')
        DJ = json.load(open(os.path.join(Wd, 'donor.json'))); BJ = json.load(open(os.path.join(Wd, 'bpr.json')))
        refn, borrowed = refn_for(DJ, blue_only)
        if racer: refn.pop('SIREN_A', None); refn.pop('SIREN_B', None)
        log('   refn', refn, '| from Charger:', borrowed)
        # donor + borrowed Charger materials
        mix = os.path.join(Wd, 'donor_mix.blend')
        need = [refn[k] for k in refn if refn[k] not in DJ]
        open(os.path.join(Wd, 'mix.py'), 'w').write('import bpy\nwith bpy.data.libraries.load(r"%s") as (s,d): d.materials=%r\nfor m in d.materials: m.use_fake_user=True\nbpy.ops.wm.save_as_mainfile(filepath=r"%s")\n' % (CHARGER, need, mix))
        run([BL, '-b', donor, '--python', os.path.join(Wd, 'mix.py')], 'mix')
        sz = (BJ['police_zmax'] - 0.2) if BJ.get('police_zmax') else 1.3   # lightbar zone = just below the highest police light
        cfg = dict(paint='livery', plate=None, brakes=True, siren_z=round(sz, 3))
        cj = os.path.join(Wd, 'cfg.json'); json.dump(dict(cfg=cfg, refn=refn), open(cj, 'w'))
        log('   cfg', cfg, '| rim', BJ['rim'], 'window', BJ['win'])
        out = os.path.join(D, 'PCPD_%s.blend' % slot)
        os.environ['CAR_CFG'] = cj
        blender(mix, 'build_car.py', bpr, slot, 'racer' if racer else 'cop', out, os.path.join(D, 'textures'), 'P%s' % slot, tag='build', must='BUILD SAVED')
        del os.environ['CAR_CFG']
        if BJ['rim']: blender(out, 'patch_wheels.py', bpr, BJ['rim'], mix, refn['RIMALPHA'], 'P%s' % slot, must='WHL saved')
        if BJ['win']: blender(out, 'patch_window_outline.py', bpr, BJ['win'])
        blender(out, 'reseat_brakes.py'); blender(out, 'post_fix.py')
        blender(out, 'place_effects.py', bpr, donor, 'driver')   # user places effects himself; this only moves the driver
        blender(out, 'ride_height.py', donor)
        if racer:
            blender(out, 'livery_split.py', *(['clear_red'] if 'clearred' in flags else []), must='')
        else:
            blender(out, 'bake_cop_livery.py')
        open(os.path.join(Wd, 'pack.py'), 'w').write('import bpy\nbpy.ops.file.pack_all()\nbpy.ops.wm.save_mainfile()\n')
        run([BL, '-b', out, '--python', os.path.join(Wd, 'pack.py')], 'pack')
        shutil.copy(out, os.path.join(D, 'backup_your_IDs', 'before_IDs.blend'))
        blender(out, 'make_ids.py', must=r"IDS \{'FINISHED'\}")
        blender(out, 'export_only.py', os.path.join(D, 'export'), must=r"EXP RESULT \{'FINISHED'\}")
        ms = glob.glob(os.path.join(D, 'export', '**', 'VEH_%s_MS.BIN' % slot), recursive=True)[0]
        blender(None, 'verify_export.py', ms, tag='verify', must=r'burnout-or-wrap shaders: \[\]')
        blender(out, 'preview_hpr.py', os.path.join(Wd, 'r'), '0.9,0.9,0.9', tag='preview')
        # sound
        sd = os.path.join(Wd, 'snd')
        unpack('hpr', os.path.join(V, 'VEH_%s_EN.BIN' % slot), os.path.join(sd, 'hprEN')); unpack('hpr', os.path.join(V, 'VEH_%s_ENCMP.BIN' % slot), os.path.join(sd, 'hprENCMP'))
        unpack('bp', eng_en, os.path.join(sd, 'bprENG')); unpack('bp', eng_ex, os.path.join(sd, 'bprEX'))
        run([PY, '-I', os.path.join(S, 'build_sound.py'), os.path.join(sd, 'hprEN'), os.path.join(sd, 'hprENCMP'), os.path.join(sd, 'bprENG'), os.path.join(sd, 'bprEX'), os.path.join(D, 'export_sound'), slot], 'sound', must='SND packed')
        for t in ('EN', 'ENCMP'):
            run([PY, '-I', os.path.join(S, 'verify_sound.py'), os.path.join(D, 'export_sound', 'bundle', 'VEH_%s_%s.BIN' % (slot, t)), os.path.join(sd, 'hpr' + t), os.path.join(D, 'export_sound', 'unpacked_VEH_%s_%s' % (slot, t)), os.path.join(sd, 'vtmp_' + t)], 'vsound', must='problems=0')
        for f in (ms, os.path.join(D, 'export_sound', 'bundle', 'VEH_%s_EN.BIN' % slot), os.path.join(D, 'export_sound', 'bundle', 'VEH_%s_ENCMP.BIN' % slot)):
            shutil.copy(f, os.path.join(D, 'INSTALL_VEHICLES'))
        log('   DONE', slot, '->', os.path.join(D, 'INSTALL_VEHICLES'))
    except Exception as e:
        log('   FAILED', spec, repr(e)[:2500])
