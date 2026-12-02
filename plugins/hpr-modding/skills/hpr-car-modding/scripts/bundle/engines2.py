import os, sys, struct
for d in sys.argv[1:]:
    gi=os.path.join(d,'GenesysInstance')
    for f in sorted(os.listdir(gi)):
        b=open(os.path.join(gi,f),'rb').read()
        if b[0x18:0x1C]!=bytes.fromhex('341E835F'): continue
        base=0x30
        flt=lambda o: struct.unpack('<f',b[base+o:base+o+4])[0]
        ptr=lambda o: struct.unpack('<I',b[base+o:base+o+4])[0]
        pc=ptr(0x60)  # power curve sub-struct header
        dptr=struct.unpack('<I',b[pc+0x10:pc+0x14])[0]
        curve=struct.unpack('<9f',b[dptr:dptr+36])
        print('%-16s %s f38=%.3g f3C=%.3g f40=%.4g f50=%.3g f68=%.3g f6C=%.3g f70=%.3g f80=%.4g | curve %s'%(os.path.basename(d),f,flt(0x38),flt(0x3C),flt(0x40),flt(0x50),flt(0x68),flt(0x6C),flt(0x70),flt(0x80),[round(x,1) for x in curve]))

