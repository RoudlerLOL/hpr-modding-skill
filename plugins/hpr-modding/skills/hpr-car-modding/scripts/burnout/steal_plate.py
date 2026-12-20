"""blender -b <car.blend> --python steal_plate.py -- <vanilla_donor.blend> <vanilla plate material name> [save]
Replace the car's plate faces with the vanilla donor's plate (geometry + all UV sets + its material and textures,
including the lightmap that makes it glow), fitted to the old plate's size/position. Old plate faces are removed.
Only new datablocks get new names; existing IDs are untouched."""
import bpy, bmesh, sys
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index('--') + 1:]
donor, pmat = args[0], args[1]; save = len(args) > 2
# find the car body + its current plate material (shader = Reflective_Emissive_AO_Livery)
PLATE_SH = 'Vehicle_Opaque_Textured_NormalMapped_Reflective_Emissive_AO_Livery'
body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.get('renderable_index') == 0 and o.users_collection
            and o.users_collection[0].get('resource_type') == 'GraphicsSpec' and any(m and m.get('shader_type') == PLATE_SH for m in o.data.materials))
me = body.data; W = body.matrix_world
old_i = [i for i, m in enumerate(me.materials) if m and m.get('shader_type') == PLATE_SH]
old_faces = [p for p in me.polygons if p.material_index in old_i]
pts = [W @ me.vertices[v].co for p in old_faces for v in p.vertices]
lo = Vector(map(min, *[tuple(p) for p in pts])); hi = Vector(map(max, *[tuple(p) for p in pts]))
print('PLATE old: %d faces, box %s..%s' % (len(old_faces), tuple(round(x, 3) for x in lo), tuple(round(x, 3) for x in hi)))
# vanilla plate from the donor
with bpy.data.libraries.load(donor) as (src, dst):
    dst.objects = list(src.objects)
vm = bpy.data.materials.get(pmat)
cand = [o for o in dst.objects if o and o.type == 'MESH' and o.get('renderable_index') == 0 and any(m and m.name == pmat for m in o.data.materials)]
vo = cand[0]; vme = vo.data; VW = vo.matrix_world
vb = bmesh.new(); vb.from_mesh(vme); vb.transform(VW)
vi = [i for i, m in enumerate(vme.materials) if m and m.name == pmat][0]
for f in [f for f in vb.faces if f.material_index != vi]: vb.faces.remove(f)
for v in [v for v in vb.verts if not v.link_faces]: vb.verts.remove(v)
# stand the vanilla plate upright: rotate its main face normal onto the old plate's facing (+y, straight back)
for dl in list(vb.verts.layers.deform.values()): vb.verts.layers.deform.remove(dl)   # vanilla bone weights: names don't come along
import math
zs =[v.co.z for v in vb.verts]; z0, z1 = min(zs), max(zs); hgt = z1 - z0
top = [v.co for v in vb.verts if v.co.z > z1 - 0.25 * hgt]; bot = [v.co for v in vb.verts if v.co.z < z0 + 0.25 * hgt]
d = sum(top, Vector()) / len(top) - sum(bot, Vector()) / len(bot)
ang = math.atan2(d.y, d.z)          # lean of the plate (top towards +y or -y)
ctr0 = sum((v.co for v in vb.verts), Vector()) / len(vb.verts)
vb.transform(Matrix.Translation(ctr0) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Translation(-ctr0))
print('PLATE vanilla tilt corrected by %.1f deg' % math.degrees(ang))
vp = [v.co for v in vb.verts]
vlo = Vector(map(min, *[tuple(p) for p in vp])); vhi = Vector(map(max, *[tuple(p) for p in vp]))
print('PLATE vanilla: %d faces, box %s..%s' % (len(vb.faces), tuple(round(x, 3) for x in vlo), tuple(round(x, 3) for x in vhi)))
# fit: x/z scaled to the old plate's width/height; y (depth) kept as vanilla thickness, placed at the old plate's rear face
sx = (hi.x - lo.x) / max(vhi.x - vlo.x, 1e-6); sz = (hi.z - lo.z) / max(vhi.z - vlo.z, 1e-6); s = min(sx, sz)
vc = (vlo + vhi) / 2; oc = (lo + hi) / 2
fit = Matrix.Translation(Vector((oc.x, hi.y + 0.002 - (vhi.y - vc.y) * s, oc.z))) @ Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation(-vc)
vb.transform(fit)
# bring into the body's local space and merge
vb.transform(W.inverted())
tmp = bpy.data.meshes.new('plate_tmp'); vb.to_mesh(tmp); vb.free()
new_mat = vm
# shared HPR textures that already exist in the car come in as NAME.001 duplicates -> point back to the originals
import re
for n in new_mat.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image and re.search(r'\.\d{3}$', n.image.name):
        base = bpy.data.images.get(n.image.name[:-4])
        if base: n.image = base
bm = bmesh.new(); bm.from_mesh(me)
for f in [f for f in bm.faces if f.material_index in old_i]: bm.faces.remove(f)
for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
bm.to_mesh(me); bm.free()
if new_mat.name not in [m.name for m in me.materials if m]: me.materials.append(new_mat)
slot = [m.name if m else None for m in me.materials].index(new_mat.name)
for L in tmp.uv_layers:
    if L.name not in me.uv_layers: me.uv_layers.new(name=L.name)
n_before = len(me.polygons)
ob_tmp = bpy.data.objects.new('plate_tmp', tmp); bpy.context.scene.collection.objects.link(ob_tmp)
for p in tmp.polygons: p.material_index = 0
tmp.materials.clear(); tmp.materials.append(new_mat)
ob_tmp.matrix_world = body.matrix_world
for o in bpy.context.view_layer.objects: o.select_set(False)
ob_tmp.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = body
with bpy.context.temp_override(active_object=body, selected_editable_objects=[body, ob_tmp], selected_objects=[body, ob_tmp]):
    bpy.ops.object.join()
# old plate material slot left unused -> drop it
for i in sorted(old_i, reverse=True):
    if me.materials[i] and me.materials[i].name != new_mat.name and not any(p.material_index == i for p in me.polygons):
        body.active_material_index = i
        with bpy.context.temp_override(object=body, active_object=body): bpy.ops.object.material_slot_remove()
if 'VColor1' in me.color_attributes:
    a = me.color_attributes['VColor1']
    for p in me.polygons[n_before:]:
        for li in p.loop_indices: a.data[li].color = (1, 1, 1, 1)
tx = [(n.name, n.image.name if n.image else None) for n in new_mat.node_tree.nodes if n.type == 'TEX_IMAGE']
print('PLATE new: %d faces, material %s %s, textures %s, scale %.3f' % (len(me.polygons) - n_before, new_mat.name, new_mat.get('shader_type'), tx, s))
for o in list(bpy.data.objects):
    if o.library: pass
for _ in range(3): bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
if save: bpy.ops.file.pack_all(); bpy.ops.wm.save_mainfile(); print('PLATE saved', bpy.data.filepath)
