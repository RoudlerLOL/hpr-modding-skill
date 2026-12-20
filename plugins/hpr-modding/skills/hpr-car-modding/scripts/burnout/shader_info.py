"""python -I shader_info.py <NFSHPR_Shaders.json> <shader_dir> <out_dir> name...
Print samplers/texcoords/params per shader and disassemble every DXBC blob of it via d3dcompiler_47 D3DDisassemble."""
import json, sys, os, ctypes, glob
js, shdir, out, *names = sys.argv[1:]
os.makedirs(out, exist_ok=True)
d = json.load(open(js))
dc = ctypes.WinDLL('d3dcompiler_47.dll')
class Blob(ctypes.Structure): pass
def disasm(b):
    pb = ctypes.c_void_p()
    hr = dc.D3DDisassemble(ctypes.c_char_p(b), ctypes.c_size_t(len(b)), 0, None, ctypes.byref(pb))
    if hr != 0: return None
    vt = ctypes.cast(ctypes.cast(pb, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    GetPtr = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(vt[3]); GetSize = ctypes.WINFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p)(vt[4])
    return ctypes.string_at(GetPtr(pb), GetSize(pb)).decode('ascii', 'replace')
for n in names:
    e = d.get(n)
    if not e: print('MISSING', n); continue
    print('SHADER %s id=%s\n  samplers=%s\n  texcoords=%s\n  params=%s' % (n, e['id'], e.get('texture_samplers'),
          sorted(k for k in e.get('vertex_descriptor', {}).get('semantics', {}) if 'TEX' in k or 'COLOR' in k), sorted(e.get('parameters', {}))))
    files = glob.glob(os.path.join(shdir, 'Shader', e['id'] + '*.dat')) + glob.glob(os.path.join(shdir, 'ShaderProgramBuffer', '*'))
    for f in glob.glob(os.path.join(shdir, 'Shader', e['id'] + '*.dat')):
        b = open(f, 'rb').read(); print('  file', os.path.basename(f), len(b), 'DXBC count', b.count(b'DXBC'))
    # programs referenced from the shader: search ShaderProgramBuffer files named in the shader resource
    sb = open(glob.glob(os.path.join(shdir, 'Shader', e['id'] + '*.dat'))[0], 'rb').read()
    progs = []
    for f in os.listdir(os.path.join(shdir, 'ShaderProgramBuffer')):
        rid = bytes.fromhex(f[:11].replace('_', '')) if len(f) >= 11 and f[2] == '_' else None
        if rid and rid in sb: progs.append(f)
    print('  programs', progs)
    for f in progs:
        b = open(os.path.join(shdir, 'ShaderProgramBuffer', f), 'rb').read()
        i = b.find(b'DXBC')
        if i < 0: continue
        size = int.from_bytes(b[i + 24:i + 28], 'little')
        txt = disasm(b[i:i + size])
        if not txt: print('    disasm failed', f, size, len(b))
        if txt:
            open(os.path.join(out, '%s__%s.asm' % (n, f)), 'w').write(txt)
            kind = 'PS' if '\nps_' in txt else 'VS' if '\nvs_' in txt else '?'
            print('   ', f, kind, 'lines', txt.count('\n'))
