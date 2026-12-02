"""Post-ID fixes on the user's GT1 ID save. Backup: backups\GT1_1111341_build_before_postID.blend
1. Steering bone: the ID save reset Sensor_009 to the 959 position (as on the TVR) -> back to the centre of the steering-wheel mesh (part 1).
2. Library textures: byte-reversed names restored (exporter looks shared rasters up by name).
3. Headlamps (user: "you illuminated the wrong thing"): the glowing white ring is the Bulbs mesh (chrome bezel, flat 16 px grey texture).
   Its lamp material (the LAMP shader material whose diffuse is 16x16) becomes unlit in place: diffuse = the model's original 16 px texture
   (not lifted), lightmap = library black. The lens (GT_HeadLens) and the projector (lightsssssss) stay lit.
Run: blender -b <ID save> --python fix_gt1_postid.py -- <as_sent.blend>"""
import bpy, os, sys
from mathutils import Vector
as_sent = sys.argv[sys.argv.index('--') + 1]
gc = next(c for c in bpy.data.collections if c.name.endswith('_Graphics'))
p1 = next(e for e in gc.objects if e.type == 'EMPTY' and e['object_index'] == 1)
steer = next(c for c in p1.children if c.type == 'MESH' and c.get('renderable_index') == 0)
vs = [steer.matrix_world @ v.co for v in steer.data.vertices]
C = Vector([(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2 for i in range(3)])
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bpy.context.view_layer.objects.active = arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones['Sensor_009']; old = eb.head.copy(); d = arm.matrix_world.inverted() @ C - eb.head; eb.head += d; eb.tail += d
bpy.ops.object.mode_set(mode='OBJECT')
print('FIX Sensor_009 %s -> %s (armature), steering centre world %s' % ([round(x, 3) for x in old], [round(x, 3) for x in arm.data.bones['Sensor_009'].head_local], [round(x, 3) for x in C]))
LIB = os.path.join((os.environ.get('HPR_ADDONS_DIR') or os.path.expandvars(r'%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons')), 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC', 'Texture')
for im in bpy.data.images:
    if not im.get('is_shared_asset'): continue
    rev = '_'.join(reversed(im.name.split('.')[0].split('_')))
    if not os.path.exists(os.path.join(LIB, im.name + '.dds')) and os.path.exists(os.path.join(LIB, rev + '.dds')):
        print('FIX library texture %s -> %s' % (im.name, rev)); im.name = rev; im.filepath = os.path.join(LIB, rev + '.dds')
bad = [im.name for im in bpy.data.images if im.get('is_shared_asset') and not os.path.exists(os.path.join(LIB, im.name + '.dds'))]
assert not bad, bad
LIB_BLACK = bpy.data.images['89_20_8C_6D']
ring = [m for m in bpy.data.materials if m.get('shader_type') == 'Vehicle_Opaque_Textured_NormalMapped_Emissive_AO'
        and m.node_tree.nodes['DiffuseTextureSampler'].image and tuple(m.node_tree.nodes['DiffuseTextureSampler'].image.size) == (16, 16)]
assert len(ring) == 1, [m.name for m in ring]; ring = ring[0]
with bpy.data.libraries.load(as_sent) as (s_, d_):
    d_.images = ['Bulbs.001_baseColor.png']
src = d_.images[0]; im = ring.node_tree.nodes['DiffuseTextureSampler'].image
assert tuple(src.size) == tuple(im.size)
im.pixels = list(src.pixels[:]); im.filepath_raw = bpy.path.abspath(im.filepath); im.file_format = 'PNG'; im.save()
ring.node_tree.nodes['LightmapLightsTextureSampler'].image = LIB_BLACK
b = next(n for n in ring.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Strength'].default_value = 0.0
bpy.data.images.remove(src)
print('FIX headlamp ring material %s: diffuse %s = original texture, lightmap -> library black (unlit)' % (ring.name, im.name))
bpy.ops.wm.save_mainfile(); print('FIX SAVED', bpy.data.filepath)
