import os, sys, struct, zlib, re
en_src, old_slot, new_slot, outdir, kind, tag = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]
d=bytearray(open(en_src,'rb').read()); assert d[:4]==b'bnd2'; d[8:12]=struct.pack('<I',1)
n,off=struct.unpack('<II',d[0x10:0x18]); dbg=struct.unpack('<I',d[0x0C:0x10])[0]
oldname='%d_%s'%(old_slot,kind); oid=zlib.crc32(oldname.lower().encode())
newname='%d_%s'%(new_slot,kind); nid=zlib.crc32(newname.lower().encode())
idx=[i for i in range(n) if struct.unpack('<I',d[off+i*0x50:off+i*0x50+4])[0]==oid]; assert len(idx)==1, idx
struct.pack_into('<I',d,off+idx[0]*0x50,nid)
mm=re.search(rb'<Resource id="[0-9a-f]{8}" type="VehicleSound" name="[^"]+"/>', bytes(d[dbg:]))
tail=bytes(d[dbg:]).replace(mm.group(0),('<Resource id="%08x" type="VehicleSound" name="%s"/>'%(nid,newname)).encode(),1)
d=d[:dbg]+tail
open(os.path.join(outdir,'VEH_%d_%s.BIN'%(new_slot,tag)),'wb').write(d)
print(tag,'table: %s %08x -> %s %08x | notes label %s -> %s'%(oldname,oid,newname,nid,mm.group(0)[-30:].decode(),newname))

