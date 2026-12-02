# gitype.py <unpacked_dir> <GI id>... : GI type hash (0x18) and readable type name from GenesysDefinition
import os, sys, re, struct
d = sys.argv[1]
gd = os.path.join(d, 'GenesysDefinition')
defs = {}
for f in os.listdir(gd):
    b = open(os.path.join(gd, f), 'rb').read()
    defs[f] = b
def name_of(h):
    hb = struct.pack('<I', h)
    for f, b in defs.items():
        if b.find(hb) in range(0, 0x40):
            s = re.findall(rb'[A-Za-z_][A-Za-z0-9_ ()]{3,}', b)
            return f, [x.decode() for x in s[:4]]
    return None, None
for gi in sys.argv[2:]:
    b = open(os.path.join(d, 'GenesysInstance', gi + '.dat'), 'rb').read()
    h = struct.unpack('<I', b[0x18:0x1C])[0]
    f, n = name_of(h)
    print('GI', gi, len(b), hex(h), f, n)
