"""Put Burnout Paradise Cavalry engine audio (Gnsu20 granular loops) into vanilla HPR GT500 sound bundles.
Only the Gnsu20 payload of each HPR Ginsu resource is replaced. HPR's own 4-byte prefix, resource IDs, VehicleSound,
Genesys and Wave resources stay vanilla, so no Burnout resource type ever enters the HPR bundle.
python -I build_sound.py <hpr_unpacked_EN> <hpr_unpacked_ENCMP> <bpr_eng_dir> <bpr_ex_dir> <out_root> <slot>"""
import os, sys, shutil, struct, subprocess
hpr_en, hpr_cmp, bpr_eng, bpr_ex, out_root, slot = sys.argv[1:7]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpr_paths
PACKER = bpr_paths.addon('bundle_packer_unpacker.py')

def gnsu(p):
    b = open(p, 'rb').read(); i = b.find(b'Gnsu20'); assert i >= 0, p
    return b[:i], b[i:]
def kind(g):
    ints = struct.unpack('<8I', g[16:48]); return 'ON' if ints[4] < ints[5] else 'OFF'
def bpr_loops(d):
    gd = os.path.join(d, 'GinsuWaveContent'); loops = []
    for f in os.listdir(gd):
        pre, g = gnsu(os.path.join(gd, f))
        size = struct.unpack('<I', pre[:4])[0]
        assert len(pre) == 16 and size == len(g), 'unexpected Burnout Ginsu header in %s' % f
        loops.append((f, g))
    res = {kind(g): (f, g) for f, g in loops}
    if len(loops) == 1:   # some Burnout engines ship one loop only (LM Classic CERB_ENG): use it for both on and off
        res = {'ON': loops[0], 'OFF': loops[0]}; print('SND note: single Ginsu loop in', d, '-> used for ON and OFF')
    elif len(res) < 2:    # header can't tell them apart (LM Classic CERB_EX): larger loop = on-load, smaller = off-load
        big, small = sorted(loops, key=lambda x: -len(x[1]))[:2]
        res = {'ON': big, 'OFF': small}; print('SND note: same-kind loops in', d, '-> ON', big[0], 'OFF', small[0])
    assert set(res) == {'ON', 'OFF'}, d
    return res
eng, ex = bpr_loops(bpr_eng), bpr_loops(bpr_ex)
# HPR VehicleSound order: [2F_F5 ON, BB_F6 OFF] = engine pair, [CB_63 ON, CA_63 OFF] = exhaust pair
# slot order from the car's own VehicleSound: 1st on/off pair = engine, 2nd pair = exhaust
gd = os.path.join(hpr_en, 'Ginsu'); vsd = os.path.join(hpr_en, 'VehicleSound')
vs = open(os.path.join(vsd, os.listdir(vsd)[0]), 'rb').read()
ids = {f[:11]: bytes.fromhex(f[:11].replace('_', '')) for f in os.listdir(gd)}
order = [k for _, k in sorted((vs.find(v), k) for k, v in ids.items() if v in vs)]
assert len(order) == 4, order
MAP = {}
for k, src in zip(order, (eng, eng, ex, ex)):
    MAP[k] = src[kind(gnsu(os.path.join(gd, k + '.dat'))[1])]
print('SND slot order', order)

def build(src, tag):
    work = os.path.join(out_root, 'unpacked_' + tag)
    if os.path.exists(work): shutil.rmtree(work)
    shutil.copytree(src, work)
    gd = os.path.join(work, 'Ginsu')
    for f in sorted(os.listdir(gd)):
        rid = f[:11]
        pre, old = gnsu(os.path.join(gd, f))
        assert len(pre) == 4, f
        bf, new = MAP[rid]
        if kind(old) != kind(new): print('SND note: header kind differs %s <- %s (slot kept by VehicleSound order)' % (f, bf))
        open(os.path.join(gd, f), 'wb').write(pre + new)
        r = struct.unpack('<I', new[28:32])[0]
        print('SND %-8s %-18s <- Burnout %-16s %s  %d Hz  (%d -> %d bytes)' % (tag, f, bf, kind(new), r, len(pre) + len(old), len(pre) + len(new)))
    ids = [f for f in os.listdir(work) if f.startswith('IDs_')][0]
    outdir = os.path.join(out_root, 'bundle'); os.makedirs(outdir, exist_ok=True)
    name = ids[4:]
    r = subprocess.run([sys.executable, '-I', PACKER, '-p', 'hpr', os.path.join(work, ids), outdir, name], capture_output=True, text=True)
    print(r.stdout[-400:], r.stderr[-400:])
    out = os.path.join(outdir, name)
    assert os.path.isfile(out), 'packing failed for ' + name
    print('SND packed', out, os.path.getsize(out))
build(hpr_en, 'VEH_%s_EN' % slot)
build(hpr_cmp, 'VEH_%s_ENCMP' % slot)
