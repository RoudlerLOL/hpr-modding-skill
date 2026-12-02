import os, sys, shutil, struct, types
from unittest import mock
sys.modules['bpy']=mock.MagicMock()
p=os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
src=open(p,encoding='utf-8').read(); m=types.ModuleType('bpu'); exec(compile(src,p,'exec'), m.__dict__)
ms_bin, outdir, name, eng, scale = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
top = float(sys.argv[6]) if len(sys.argv)>6 else None
os.makedirs(outdir, exist_ok=True)
work=os.path.join(outdir,'_work')
if os.path.exists(work): shutil.rmtree(work)
os.makedirs(work)
assert m.unpack_bundle_hp(ms_bin, work, 'hpr', 'IDs_'+name)==0
f=os.path.join(work,'GenesysInstance',eng+'.dat'); d=bytearray(open(f,'rb').read())
assert d[0x18:0x1C]==bytes.fromhex('341E835F')
pc=struct.unpack('<I',d[0x90:0x94])[0]; dp=struct.unpack('<I',d[pc+0x10:pc+0x14])[0]
cv=list(struct.unpack('<9f',d[dp:dp+36])); before=cv[6:9]
for k in (6,7,8): cv[k]=round(cv[k]*scale,1)
struct.pack_into('<9f',d,dp,*cv); print('torque',before,'->',cv[6:9])
if top is not None:
    old=struct.unpack('<f',d[0xB0:0xB4])[0]; struct.pack_into('<f',d,0xB0,top); print('top speed field',old,'->',top)
open(f,'wb').write(d)
ids=os.path.join(work,'IDs_'+name)
print('pack:', m.pack_bundle_hp(ids, outdir, name, 'hpr'))
shutil.rmtree(work)

