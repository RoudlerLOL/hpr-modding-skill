"""paint_tool.py - list or change a car's colours (palette + paints) in an HPR MS bundle, in place. Nothing is added.

Usage (outside Blender):
  python -I paint_tool.py list  <VEH_slot_MS.BIN | unpacked_dir>
  python -I paint_tool.py apply <VEH_slot_MS.BIN> <spec.json> <out_dir>

spec.json (every key optional):
{
  "paints": {
    "28_3A_06_00": {                      # a paint GI (type 65BE08A6) that is IN this bundle
      "copy_from": "9F_1E_0C_00",         # first copy another paint's whole content (same bundle ID, or a path to a .dat); self-ID kept
      "edge": "#062664",                  # colour 1 at 0x30 (darker 'edge'/flop), sRGB hex or [r,g,b] 0-255
      "face": "#0F52BA",                  # colour 2 at 0x40 (main 'face' colour), sRGB hex or [r,g,b] 0-255
      "name_entry": "CD_78_04_00",        # 0x68: global colour-name entry to borrow (e.g. stock CCX blue)
      "dialogue_index": 7,                # 0x6C: 0 black 1 silver 2 grey/silver 3 green 4 red 5 orange-red 6 yellow 7 blue 8 purple
      "keep_preset": false                # default false: 0x50 preset ref set to 0, so the game uses YOUR colours
    }
  },
  "palette": ["28_3A_06_00", "..."]       # simple layout: paint IDs in menu order (amount = list length)
                                          # scheme layout (Veyron/Chiron): [["body_id","second_id"], ...]
}
The amount can only go DOWN or stay (the palette array is not grown). To get more colours than the slot has, see the handoff
(section 7.2, 'More colours than the slot has')."""
import os, sys, json, struct, shutil, types
from unittest import mock

PAINT_T = bytes.fromhex('a608be65')     # raw bytes at 0x18 (display 65BE08A6)
PAL_T = bytes.fromhex('f86a3ad3')       # raw bytes at 0x18 (display D33A6AF8)
H = lambda s: bytes.fromhex(s.replace('_', ''))
ID = lambda b: '_'.join('%02X' % x for x in b[:4])
s2l = lambda c: (c / 255.0 / 12.92) if c / 255.0 <= 0.04045 else ((c / 255.0 + 0.055) / 1.055) ** 2.4
l2s = lambda v: max(0, min(255, round(255 * ((v * 12.92) if v <= 0.0031308 else (1.055 * v ** (1 / 2.4) - 0.055)))))


def packer():
    sys.modules['bpy'] = mock.MagicMock()
    p = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
    m = types.ModuleType('bpu'); exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), m.__dict__)
    return m


def links_of(b):
    """offset-in-struct -> file offset of its link-table entry (the 4 ID bytes)."""
    out = {}; i = len(b) - 0x10
    while i >= 0 and b[i + 7] in (0, 1) and (struct.unpack_from('<I', b, i + 8)[0] & 0x80000000):
        out[struct.unpack_from('<I', b, i + 8)[0] & 0x7FFFFFFF] = i; i -= 0x10
    return out


def rgb(v):
    if isinstance(v, str):
        v = v.lstrip('#'); v = [int(v[k:k + 2], 16) for k in (0, 2, 4)]
    assert len(v) == 3 and all(0 <= c <= 255 for c in v), v
    return [s2l(c) for c in v]


def load(gi):
    pals, paints = {}, {}
    for f in sorted(os.listdir(gi)):
        b = open(os.path.join(gi, f), 'rb').read()
        if b[0x18:0x1C] == PAL_T: pals[f[:11]] = b
        elif b[0x18:0x1C] == PAINT_T: paints[f[:11]] = b
    return pals, paints


def layout(b):
    """('scheme', array_off, n_schemes, n2) for Veyron-style palettes, else ('list', 0x50, count, stride)."""
    arr, n1, n2 = struct.unpack_from('<QII', b, 0x30)
    if n1:
        return ('scheme', arr, n1, n2)
    a, cnt, stride = struct.unpack_from('<QII', b, 0x40)
    return ('list', a, cnt, stride)


def entries(b):
    L = links_of(b); kind, a, n, x = layout(b)
    if kind == 'list':
        return kind, [ID(b[L[a + 0x10 * i]:]) if (a + 0x10 * i) in L else '?' for i in range(n)]
    out = []
    for i in range(n):
        s = struct.unpack_from('<Q', b, a + 8 * i)[0]
        out.append([ID(b[L[s + o]:]) if (s + o) in L else '?' for o in (0x30, 0x40)])
    return kind, out


def describe(pid, p):
    c1 = struct.unpack_from('<3f', p, 0x30); c2 = struct.unpack_from('<3f', p, 0x40)
    L = links_of(p); callout = ID(p[L[0x140]:]) if 0x140 in L else '-'
    return ('%s %dB edge #%02X%02X%02X face #%02X%02X%02X | preset 0x50 %s | name 0x68 %s | dialogue %d | finish 0x100 %s | callout %s' % (
        pid, len(p), *[l2s(v) for v in c1], *[l2s(v) for v in c2], ID(p[0x50:]) if p[0x50:0x54] != b'\0' * 4 else '0',
        ID(p[0x68:]), struct.unpack_from('<I', p, 0x6C)[0], [round(v, 3) for v in struct.unpack_from('<4f', p, 0x100)], callout))


def do_list(gi):
    pals, paints = load(gi)
    for k, b in pals.items():
        kind, e = entries(b); lay = layout(b)
        print('PALETTE %s layout=%s amount=%d (%s)' % (k, kind, lay[2], 'schemes at 0x38/0x3C' if kind == 'scheme' else 'count at 0x48'))
        for i, x in enumerate(e): print('  %2d %s' % (i, x))
    for k, p in paints.items(): print('PAINT', describe(k, p))


def do_apply(ms, spec_path, outdir):
    spec = json.load(open(spec_path, encoding='utf-8-sig'))
    name = os.path.splitext(os.path.basename(ms))[0]
    m = packer(); work = os.path.join(outdir, '_work')
    if os.path.exists(work): shutil.rmtree(work)
    os.makedirs(work)
    assert m.unpack_bundle_hp(ms, work, 'hpr', 'IDs_' + name) == 0
    gi = os.path.join(work, 'GenesysInstance')
    before = {t: len(os.listdir(os.path.join(work, t))) for t in os.listdir(work) if os.path.isdir(os.path.join(work, t))}
    pals, paints = load(gi)
    for pid, ch in spec.get('paints', {}).items():
        assert pid in paints, ('not a paint in this bundle', pid)
        f = os.path.join(gi, pid + '.dat'); p = bytearray(paints[pid])
        if 'copy_from' in ch:
            src = ch['copy_from']
            s = bytearray(open(src if os.path.isfile(src) else os.path.join(gi, src + '.dat'), 'rb').read())
            assert s[0x18:0x1C] == PAINT_T, ('copy_from is not a paint', src)
            s[0x1C:0x20] = p[0x1C:0x20]; p = s
        if 'edge' in ch: struct.pack_into('<4f', p, 0x30, *rgb(ch['edge']), 1.0)
        if 'face' in ch: struct.pack_into('<4f', p, 0x40, *rgb(ch['face']), 1.0)
        if not ch.get('keep_preset', False): p[0x50:0x54] = b'\0' * 4
        if 'name_entry' in ch: p[0x68:0x6C] = H(ch['name_entry'])
        if 'dialogue_index' in ch: struct.pack_into('<I', p, 0x6C, int(ch['dialogue_index']))
        open(f, 'wb').write(p); paints[pid] = bytes(p); print('PAINT', describe(pid, p))
    if 'palette' in spec:
        assert len(pals) == 1, ('expected one palette', list(pals))
        k = next(iter(pals)); b = bytearray(pals[k]); L = links_of(b); kind, a, n, x = layout(b); want = spec['palette']
        assert 1 <= len(want) <= n, ('amount must be 1..%d (cannot grow the array)' % n, len(want))
        if kind == 'list':
            for i, pid in enumerate(want):
                assert pid in paints, ('not a paint in this bundle', pid); b[L[a + 0x10 * i]:L[a + 0x10 * i] + 4] = H(pid)
            struct.pack_into('<I', b, 0x48, len(want))
        else:
            for i, (body, second) in enumerate(want):
                s = struct.unpack_from('<Q', b, a + 8 * i)[0]
                for off, pid in ((s + 0x30, body), (s + 0x40, second)):
                    assert pid in paints and off in L, (pid, hex(off)); b[L[off]:L[off] + 4] = H(pid)
            struct.pack_into('<II', b, 0x38, len(want), len(want))
        open(os.path.join(gi, k + '.dat'), 'wb').write(b)
        print('PALETTE %s (%s) amount %d -> %d: %s' % (k, kind, n, len(want), want))
    after = {t: len(os.listdir(os.path.join(work, t))) for t in os.listdir(work) if os.path.isdir(os.path.join(work, t))}
    assert before == after, ('entry count changed', before, after)
    print('PACK', m.pack_bundle_hp(os.path.join(work, 'IDs_' + name), outdir, name, 'hpr'))
    shutil.rmtree(work)
    os.replace(os.path.join(outdir, name), os.path.join(outdir, name + '.BIN')); print('DONE', os.path.join(outdir, name + '.BIN'))


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'list':
        src = sys.argv[2]
        if os.path.isdir(src):
            do_list(os.path.join(src, 'GenesysInstance'))
        else:
            import tempfile
            m = packer(); t = tempfile.mkdtemp()
            assert m.unpack_bundle_hp(src, t, 'hpr', 'IDs') == 0
            do_list(os.path.join(t, 'GenesysInstance')); shutil.rmtree(t)
    elif mode == 'apply':
        do_apply(*sys.argv[2:5])
    else:
        raise SystemExit(__doc__)
