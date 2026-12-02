import re, sys
for fn in sys.argv[1:]:
    print('=====', fn)
    for l in open(fn):
        s = l.rstrip(); ind = len(s) - len(s.lstrip()); t = s.lstrip()
        if t.startswith(('COLL', 'EMPTY')):
            s = re.sub(r"'(Flags|unknown_0x25|unknown_0x19|is_shared_asset|model_has_tint_data)': [^,}]+,? ?", '', s)
            print(s[:280])
        elif t.startswith('MESH'):
            name = t.split()[1]
            if '.001' in name: continue
            m = re.search(r"renderable_index': (\d+)", s); fl = re.search(r"flags1': (-?\d+)", s)
            mm = re.search(r'\| (v\d+ f\d+) mats=(\[.*?\])', s); bb = re.search(r'bb=(.*?)( VC|$)', s)
            print(' ' * ind + 'MESH', name, 'ri', m and m.group(1), 'fl1', fl and fl.group(1), mm and mm.group(1), (mm.group(2)[:200] if mm else ''), bb and bb.group(1))
        elif t.startswith('MAT'):
            if '--mats' in sys.argv[0:1]: pass
        elif t and not t.startswith('===='):
            print(s[:200])
