# xref.py <unpacked_dir> <ID AA_BB_CC_DD>... : which files contain these IDs (as 4 bytes LE as written), plus offsets
import os, sys
d = sys.argv[1]
ids = sys.argv[2:]
files = [(r, f) for r, _, fs in os.walk(d) for f in fs]
for i in ids:
    pat = bytes(int(x, 16) for x in i.split('_')[:4])
    hits = []
    for r, f in files:
        b = open(os.path.join(r, f), 'rb').read()
        k = b.find(pat)
        offs = []
        while k >= 0 and len(offs) < 6:
            offs.append(hex(k)); k = b.find(pat, k + 1)
        if offs: hits.append(f"{os.path.basename(r)}\\{f}@{','.join(offs)}")
    print('XREF', i, hits)
