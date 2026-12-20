"""Where the Burnout scripts find Blender, the add-ons and the game. Override with environment variables:
HPR_BLENDER = Blender 3.6's blender.exe, HPR_ADDONS_DIR = its add-ons folder, BURNOUT_DIR = the BurnoutPR game folder."""
import os, glob
def blender():
    c = [os.environ.get('HPR_BLENDER', ''), os.path.expanduser(r'~\Downloads\Blender 3.6\blender.exe'),
         r'C:\Program Files\Blender Foundation\Blender 3.6\blender.exe']
    for p in c:
        if p and os.path.isfile(p): return p
    raise SystemExit('ERR Blender 3.6 not found: set HPR_BLENDER to its blender.exe')
def addon(name):
    d = os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')
    p = os.path.join(d, name)
    if not os.path.isfile(p): raise SystemExit('ERR %s not found: install the add-on into Blender 3.6 or set HPR_ADDONS_DIR' % p)
    return p
def game():
    p = os.environ.get('BURNOUT_DIR') or r'C:\Program Files (x86)\Steam\steamapps\common\BurnoutPR'
    if not os.path.isfile(os.path.join(p, 'VEHICLES', 'VEHICLELIST.BUNDLE')): raise SystemExit('ERR Burnout Paradise Remastered not found in %s: set BURNOUT_DIR' % p)
    return p
