import os, sys, shutil, struct, types, zlib, re
from unittest import mock
sys.modules['bpy']=mock.MagicMock()
p=os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
src=open(p,encoding='utf-8').read(); m=types.ModuleType('bpu'); exec(compile(src,p,'exec'), m.__dict__)
ms_unlocked, old_slot, new_slot, outdir = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
OLD=struct.pack('<I',old_slot); NEW=struct.pack('<I',new_slot); N=lambda b: '_'.join('%02X'%x for x in b)
os.makedirs(outdir, exist_ok=True)
work=os.path.join(outdir,'_work')
if os.path.exists(work): shutil.rmtree(work)
os.makedirs(work)
assert m.unpack_bundle_hp(ms_unlocked, work, 'hpr', 'IDs_VEH_%d_MS.BIN'%new_slot)==0
for t,suf in (('GenesysInstance',''),('GenesysInstance','_2'),('GraphicsSpec','_1')):
    a=os.path.join(work,t,N(OLD)+suf+'.dat'); b=os.path.join(work,t,N(NEW)+suf+'.dat')
    d=bytearray(open(a,'rb').read())
    if t=='GenesysInstance': assert d[0x1C:0x20]==OLD; d[0x1C:0x20]=NEW
    open(b,'wb').write(d); os.remove(a)
left=[f for r,_,fs in os.walk(work) for f in fs if not f.startswith('IDs') and OLD in open(os.path.join(r,f),'rb').read()]
print('files still containing old slot id:', left)
ids=os.path.join(work,'IDs_VEH_%d_MS.BIN'%new_slot)
b=bytearray(open(ids,'rb').read()); off=struct.unpack('<I',b[0x14:0x18])[0]; n=(len(b)-off)//0x50; c=0
for i in range(n):
    e=off+i*0x50
    if b[e:e+4]==OLD: b[e:e+4]=NEW; c+=1
open(ids,'wb').write(b); print('IDs entries renamed:', c, '| table entries', n, '(none added)')
print('pack MS:', m.pack_bundle_hp(ids, outdir, 'VEH_%d_MS.BIN'%new_slot, 'hpr'))
shutil.rmtree(work)

