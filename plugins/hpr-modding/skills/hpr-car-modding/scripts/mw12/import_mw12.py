"""Import a Most Wanted 2012 car into a new .blend without installing anything in the user's Blender.
Usage: "<3.6 blender.exe>" -b --factory-startup --python-exit-code 9 --python import_mw12.py -- <VEH_<id>_HI.BNDL> <out.blend>
                           <NFS-MW2012-Import-Export-Tools.zip> <game library folder>
Prints the objects and the material/texture list. The importer's own "failed to open ..." lines name every file the library
folder lacks: get them with extract_library.py and import again (into a new file)."""
import bpy, os, sys, tempfile, zipfile
car, out, addon, lib = [os.path.abspath(x) for x in sys.argv[sys.argv.index('--') + 1:][:4]]
if os.path.exists(out): raise SystemExit('ERR %s exists already' % out)
tmp = tempfile.mkdtemp(prefix='mw12_addon_')
with zipfile.ZipFile(addon) as z: z.extractall(tmp)
sys.path.insert(0, tmp)
bpy.context.preferences.addons.new().module = 'nfsmw12_tools'
import nfsmw12_tools
nfsmw12_tools.register()
bpy.context.preferences.addons['nfsmw12_tools'].preferences.library_path = lib      # this run only, never saved
from nfsmw12_tools import paths
if not paths.library(): raise SystemExit('ERR no NFSMW_Library_PC folder in %s' % lib)
r = bpy.ops.import_nfsmw_fast.data(filepath=car, resource_version='OPT_A', resource_type='OPT_B', is_bundle=True, clear_scene=True)
if 'FINISHED' not in r or not bpy.data.meshes: raise SystemExit('ERR import gave %s' % (r,))
for o in bpy.data.objects:
    if o.type == 'MESH' and o.get('renderable_index', 0) == 0:
        print('MESH', o.name, 'parent', o.parent.name if o.parent else None, o.parent.get('placement', '') if o.parent else '', o.parent.get('object_index', '') if o.parent else '', len(o.data.vertices), 'verts')
for m in bpy.data.materials:
    t = [(n.name, n.image.name, tuple(n.image.size)) for n in (m.node_tree.nodes if m.node_tree else []) if n.type == 'TEX_IMAGE' and n.image]
    print('MAT', m.name, m.get('shader_type'), t)
bpy.ops.wm.save_as_mainfile(filepath=out)
print('IMPORTED %d objects, %d materials, %d images -> %s' % (len(bpy.data.objects), len(bpy.data.materials), len(bpy.data.images), out))
