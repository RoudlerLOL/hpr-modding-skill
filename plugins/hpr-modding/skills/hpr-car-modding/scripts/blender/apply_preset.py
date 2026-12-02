"""Copy a tuned reference material's HPR values onto materials in the open blend (in place).
Usage:
  blender -b <file.blend> --python apply_preset.py -- list
  blender -b <file.blend> --python apply_preset.py -- <role> <material> [<material> ...] [--force] [--save]
Roles come from references/materials/presets.json. Copies shader_type + every HPR custom property, then the preset's 'set'
overrides. Textures are NOT changed (they belong to your car); the reference's library textures are printed as hints.
A material whose shader_type differs from the preset is skipped unless --force (its sampler nodes may not match the new shader).
Back up the blend first."""
import bpy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MATDIR = os.path.normpath(os.path.join(HERE, '..', '..', 'references', 'materials'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
flags = {a for a in argv if a.startswith('--')}
args = [a for a in argv if not a.startswith('--')]
presets = json.load(open(os.path.join(MATDIR, 'presets.json'), encoding='utf-8'))
presets.pop('_about', None)

if not args or args[0] == 'list':
    for k, v in presets.items():
        print('PRESET %-18s %-20s %s  %s' % (k, v['source'], v['material'], v.get('notes', '')))
    sys.exit(0)

role, targets = args[0], args[1:]
if role not in presets:
    raise SystemExit('ERR unknown role %r (run with: list)' % role)
p = presets[role]
ref = json.load(open(os.path.join(MATDIR, p['source'] + '.json'), encoding='utf-8'))['materials'][p['material']]
props = dict(ref['props']); props.pop('is_shared_asset', None)
props.update(p.get('set', {}))

done = 0
for name in targets:
    m = bpy.data.materials.get(name)
    if m is None:
        print('ERR no material', name); continue
    cur = m.get('shader_type')
    if cur and cur != props['shader_type'] and '--force' not in flags:
        print('SKIP %s: shader %s != preset %s (use --force to switch)' % (name, cur, props['shader_type'])); continue
    for k, v in props.items():
        m[k] = v
    done += 1
    print('FIX %s <- %s (%s %s)' % (name, role, p['source'], p['material']))

lib = [(slot, t['image']) for slot, t in ref['textures'].items() if t.get('shared_library')]
if lib:
    print('HINT reference uses library textures (reusable):', lib)
if p.get('notes'):
    print('NOTE', p['notes'])
if done and '--save' in flags:
    bpy.ops.wm.save_mainfile(); print('SAVED', bpy.data.filepath)
elif done:
    print('NOTE not saved (add --save)')
