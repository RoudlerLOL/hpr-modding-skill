import os
import sys,types,importlib.util as u
sys.modules['bpy']=types.ModuleType('bpy')
p=os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'bundle_packer_unpacker.py')
s=u.spec_from_file_location('bpu',p); m=u.module_from_spec(s); s.loader.exec_module(m)
try:
    print('status', m.unpack_bundle_hp(sys.argv[1], sys.argv[2], 'hpr', 'IDs_test.BIN'))
except Exception as e:
    print('EXCEPTION', type(e).__name__, e)
