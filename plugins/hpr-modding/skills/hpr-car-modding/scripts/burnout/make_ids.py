"""blender -b <car.blend> --python make_ids.py
Generate resource IDs exactly like the user does (criterion_modding_helpers: mesh.nfs_crc32, append type + random int).
Only names that are not already valid IDs change. Duplicate '.001' copies of an existing image are remapped first.
Saves the file. Back it up first."""
import bpy, re
for im in list(bpy.data.images):
    m = re.fullmatch(r'([0-9A-F]{2}(?:_[0-9A-F]{2}){3})\.\d+', im.name)
    if m and m.group(1) in bpy.data.images:
        im.user_remap(bpy.data.images[m.group(1)]); bpy.data.images.remove(im)
before = {id(x): x.name for coll in (bpy.data.objects, bpy.data.materials, bpy.data.images) for x in coll}
print('IDS', bpy.ops.mesh.nfs_crc32(append_type=True, append_random_int=True))
for coll in (bpy.data.objects, bpy.data.materials, bpy.data.images):
    for x in coll:
        if before.get(id(x)) not in (None, x.name): print('IDS %s -> %s' % (before[id(x)], x.name))
bpy.ops.wm.save_mainfile()
