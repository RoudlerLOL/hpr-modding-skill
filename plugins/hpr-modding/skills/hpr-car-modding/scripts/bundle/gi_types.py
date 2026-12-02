# gi_types.py <unpackedA> <unpackedB>: GenesysInstance types side by side (type hash, readable name, IDs + sizes, equal-content flag)
import os, sys, re, collections
def load(d):
    gd = os.path.join(d, 'GenesysDefinition'); gi = os.path.join(d, 'GenesysInstance')
    names = {}
    for f in os.listdir(gd):
        b = open(os.path.join(gd, f), 'rb').read()
        s = re.findall(rb'[A-Za-z_][A-Za-z0-9_ ()]{3,}', b)
        names[b[0x18:0x1C] if len(b) > 0x1C else b''] = s[0].decode() if s else '?'
    by = collections.defaultdict(list)
    for f in sorted(os.listdir(gi)):
        b = open(os.path.join(gi, f), 'rb').read(); by[b[0x18:0x1C]].append((f[:-4], len(b), b))
    return by, names
A, na = load(sys.argv[1]); B, nb = load(sys.argv[2])
def nm(h):
    for d in (na, nb):
        for k, v in d.items():
            if k == h: return v
    return '?'
for h in sorted(set(A) | set(B), key=lambda h: nm(h)):
    a = A.get(h, []); b = B.get(h, [])
    same = [x[0] for x in a if any(x[2][0x20:] == y[2][0x20:] for y in b)]
    print('%s %-28s A %-60s B %-60s same %s' % (h[::-1].hex().upper(), nm(h)[:28], [(i, s) for i, s, _ in a][:4], [(i, s) for i, s, _ in b][:4], len(same)))
