"""Check that the HPR modding tools can find what they need. Usage: python -I check_setup.py [<blender.exe>]"""
import os, sys, subprocess

ok = True
def check(label, cond, hint=''):
    global ok
    print(('OK   ' if cond else 'MISS ') + label + ('' if cond else '  -> ' + hint))
    ok &= bool(cond)

addons = os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')
print('add-ons folder:', addons, '(set HPR_ADDONS_DIR to override)')
check('add-ons folder exists', os.path.isdir(addons), 'install Blender 3.6 and the HPR add-ons, or set HPR_ADDONS_DIR')
for f in ('bundle_packer_unpacker.py', 'import_nfshpr_models.py', 'export_hpr_models.py', 'criterion_modding_helpers.py'):
    check(f, os.path.isfile(os.path.join(addons, f)), "install DGIorio's HPR add-ons into Blender 3.6")
lib = os.path.join(addons, 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC')
check('game library (NFSHPR_Library_PC)', os.path.isdir(os.path.join(lib, 'Texture')), 'comes with the HPR add-ons')
check('Python >= 3.8', sys.version_info >= (3, 8), 'install a recent Python 3')
try:
    import numpy  # noqa
    check('numpy (some bundle scripts)', True)
except ImportError:
    check('numpy (some bundle scripts)', False, 'pip install numpy')
if len(sys.argv) > 1:
    exe = sys.argv[1]
    check('blender.exe exists', os.path.isfile(exe), 'pass the path to Blender 3.6')
    if os.path.isfile(exe):
        v = subprocess.run([exe, '-b', '--version'], capture_output=True, text=True).stdout
        check('Blender is 3.6', 'Blender 3.6' in v, 'the HPR add-ons need Blender 3.6 (found: %s)' % v.splitlines()[0] if v else '?')
print('ALL OK' if ok else 'SOME CHECKS FAILED')
