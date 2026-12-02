"""Compare two effects_dump.py outputs per root: EffectId, copy counts, copy positions. Usage: python -I efx_cmp.py <vanilla.txt> <ids.txt>"""
import re, sys, collections
def load(f):
    roots = collections.OrderedDict(); cur = None
    for l in open(f):
        if l.startswith('COLL'): continue
        m = re.match(r'(\s*)(\S+) \[(\w+)\] loc=(\[[^\]]*\])', l)
        if not m: continue
        d = len(m.group(1)) // 2; eid = re.search(r"'EffectId': (\d+)", l)
        if d == 0: cur = m.group(2); roots[cur] = [eid.group(1) if eid else '?', [], m.group(4)]
        else: roots[cur][1].append((m.group(2), m.group(4)))
    return roots
V = load(sys.argv[1]); U = load(sys.argv[2])
for r in sorted(set(V) | set(U), key=lambda r: ((V.get(r) or U.get(r))[0], r)):
    v = V.get(r); u = U.get(r)
    print('%-18s id %-7s van %-2s ids %-2s | van %s | ids %s' % (r, (v or u)[0], len(v[1]) if v else '-', len(u[1]) if u else '-',
          [x[1] for x in v[1]][:4] if v else '', [x[1] for x in u[1]][:8] if u else ''))
