import sys, struct, os
b = open(sys.argv[1], 'rb').read(); vehdir = sys.argv[2]; key = sys.argv[3].upper()
CH = ' -/0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_'
def dec(v):
    s = ''
    for _ in range(12): s = CH[v % 40] + s; v //= 40
    return s.strip()
n = struct.unpack('<I', b[0:4])[0]
for i in range(n):
    r = b[0x10 + i * 0x108: 0x10 + (i + 1) * 0x108]
    name = r[0x30:0x70].split(b'\0')[0].decode('ascii', 'replace')
    if key in name.upper():
        code = dec(struct.unpack('<Q', r[0:8])[0]); parent = dec(struct.unpack('<Q', r[8:16])[0])
        wheel = r[0x10:0x30].split(b'\0')[0].decode('ascii', 'replace')
        print('VEH %-10s parent=%-10s %-30s wheel=%s GR=%s' % (code, parent or '-', name, wheel, os.path.exists(os.path.join(vehdir, 'VEH_%s_GR.BIN' % code))))
