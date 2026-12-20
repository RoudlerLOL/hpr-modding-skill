import os, sys, struct, re
w = sys.argv[1]
def gin(p):
    b = open(p, 'rb').read(); i = b.find(b'Gnsu20'); g = b[i:]
    f = struct.unpack('<2f', g[8:16]); ints = struct.unpack('<8I', g[16:48])
    kind = 'ON(asc)' if ints[4] < ints[5] else 'OFF(desc)'
    return dict(size=len(b), prefix=b[:i].hex(), rpm=(round(f[0]), round(f[1])), grains=ints[1], samples=ints[2], rate=ints[3], kind=kind)
for d in sorted(os.listdir(w)):
    full = os.path.join(w, d)
    for sub in ('Ginsu', 'GinsuWaveContent'):
        sd = os.path.join(full, sub)
        if os.path.isdir(sd):
            for f in sorted(os.listdir(sd)): print('G %-22s %-18s %s' % (d, f, gin(os.path.join(sd, f))))
    # who references each Ginsu id (little endian 32-bit id from file name)
    if d.startswith('hpr_'):
        gids = {f[:11]: bytes.fromhex(f[:11].replace('_', '')) for f in os.listdir(os.path.join(full, 'Ginsu'))}
        for sub in ('VehicleSound', 'GenesysInstance', 'GenesysDefinition'):
            sd = os.path.join(full, sub)
            if not os.path.isdir(sd): continue
            for f in sorted(os.listdir(sd)):
                b = open(os.path.join(sd, f), 'rb').read()
                hits = sorted((b.find(v), k) for k, v in gids.items() if v in b)
                print('R %-22s %-14s %-22s refs(offset,ginsu)=%s' % (d, sub, f, hits))
        ids = open(os.path.join(full, 'IDs_' + d[4:] + '.BIN'), 'rb').read() if os.path.exists(os.path.join(full, 'IDs_' + d[4:] + '.BIN')) else b''
        names = re.findall(rb'name="([^"]+)"', ids)
        if names: print('N %-22s %s' % (d, [n.decode() for n in names][:40]))
