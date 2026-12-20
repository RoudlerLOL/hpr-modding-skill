"""blender -b <cavalry.blend> --python preview_hpr.py -- <out_prefix> <paint r,g,b>
Approximate the HPR shaders (from the disassembly) so the build can be checked before going in game.
Does NOT save the blend."""
import bpy, sys, math
from mathutils import Vector
args = sys.argv[sys.argv.index('--') + 1:]
out, paint = args[0], tuple(float(x) for x in args[1].split(','))
def img(m, n):
    x = m.node_tree.nodes.get(n) if m.node_tree else None
    return x.image if x and x.image and x.image.size[0] else None
def setup(m):
    st = str(m.get('shader_type', ''))
    nt = m.node_tree; nodes = nt.nodes; L = nt.links
    keep = {n.name: n.image for n in nodes if n.type == 'TEX_IMAGE'}
    nodes.clear()
    o = nodes.new('ShaderNodeOutputMaterial'); bsdf = nodes.new('ShaderNodeBsdfPrincipled'); L.new(bsdf.outputs[0], o.inputs[0])
    def t(name, uv='UVMap'):
        im = keep.get(name)
        if not im: return None
        n = nodes.new('ShaderNodeTexImage'); n.image = im; u = nodes.new('ShaderNodeUVMap'); u.uv_map = uv; L.new(u.outputs[0], n.inputs[0]); return n
    md = list(m.get('materialDiffuse', [0.5, 0.5, 0.5, 1]))[:3]
    bsdf.inputs['Base Color'].default_value = (*md, 1)
    if 'PaintGloss' in st:
        d = t('DiffuseTextureSampler', 'UV3Map')
        mix = nodes.new('ShaderNodeMixRGB'); mix.inputs[1].default_value = (*paint, 1)
        if d and 'Two_PaintGloss' in st:   # mask alpha selects the secondary colour (white in the preview)
            L.new(d.outputs[1], mix.inputs[0]); mix.inputs[2].default_value = (0.85, 0.85, 0.85, 1)
        elif d: L.new(d.outputs[1], mix.inputs[0]); L.new(d.outputs[0], mix.inputs[2])
        else: mix.inputs[0].default_value = 0
        L.new(mix.outputs[0], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.15; bsdf.inputs['Clearcoat'].default_value = 1.0
    elif 'Glass_LocalEmissive' in st:
        c = list(m.get('gEmissiveColour', [1, 0, 0, 1]))[:3]; s = max(c) or 1
        bsdf.inputs['Base Color'].default_value = (c[0] / s, c[1] / s, c[2] / s, 1); bsdf.inputs['Emission'].default_value = (c[0] / s, c[1] / s, c[2] / s, 1); bsdf.inputs['Emission Strength'].default_value = 3
    elif 'Glass' in st:
        bsdf.inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1); bsdf.inputs['Roughness'].default_value = 0.0; bsdf.inputs['Alpha'].default_value = 0.55
        m.blend_method = 'BLEND'
    elif st == 'Vehicle_Opaque_Reflective':
        bsdf.inputs['Metallic'].default_value = 1; bsdf.inputs['Roughness'].default_value = 0.0; bsdf.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1)
    elif 'Emissive_AO' in st and 'Textured' in st:     # lamps: diffuse + lightmap glow (headlights G, brake R, reverse B all "on")
        d = t('DiffuseTextureSampler'); lm = t('LightmapLightsTextureSampler')
        if d:
            mix = nodes.new('ShaderNodeMixRGB'); mix.inputs[1].default_value = (*md, 1); L.new(d.outputs[1], mix.inputs[0]); L.new(d.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], bsdf.inputs['Base Color'])
            if st.startswith('Vehicle_1Bit'):   # HPR pixel shader alpha-tests (discard) on diffuse alpha
                L.new(d.outputs[1], bsdf.inputs['Alpha']); m.blend_method = 'CLIP'; m.shadow_method = 'CLIP'
        if lm:
            sep = nodes.new('ShaderNodeSeparateColor'); L.new(lm.outputs[0], sep.inputs[0])
            acc = None
            for i, key in enumerate(('LightmappedLightsRedChannelColour', 'LightmappedLightsGreenChannelColour', 'LightmappedLightsBlueChannelColour')):
                c = list(m.get(key, [1, 1, 1, 1]))[:3]
                mul = nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; mul.inputs[2].default_value = (*c, 1)
                L.new(sep.outputs[i], mul.inputs[1])
                if acc is None: acc = mul
                else:
                    add = nodes.new('ShaderNodeMixRGB'); add.blend_type = 'ADD'; add.inputs[0].default_value = 1; L.new(acc.outputs[0], add.inputs[1]); L.new(mul.outputs[0], add.inputs[2]); acc = add
            L.new(acc.outputs[0], bsdf.inputs['Emission']); bsdf.inputs['Emission Strength'].default_value = list(m.get('mSelfIlluminationMultiplier', [1]))[0]
    elif 'Reflective' in st and 'Textured' in st and not img(m, 'DiffuseTextureSampler') or st.endswith('Normalmapped_Reflective_AO'):
        bsdf.inputs['Metallic'].default_value = 1; bsdf.inputs['Roughness'].default_value = 0.08; bsdf.inputs['Base Color'].default_value = (0.85, 0.85, 0.87, 1)
    else:
        d = t('DiffuseTextureSampler')
        if d:
            if '1Bit' in st or 'Alpha' in st:
                L.new(d.outputs[0], bsdf.inputs['Base Color']); L.new(d.outputs[1], bsdf.inputs['Alpha']); m.blend_method = 'CLIP'
            elif 'Wheel' in st or 'Tyre' in st:
                L.new(d.outputs[0], bsdf.inputs['Base Color'])
                if 'Wheel_Opaque' in st: bsdf.inputs['Metallic'].default_value = 0.8; bsdf.inputs['Roughness'].default_value = 0.2
                else: bsdf.inputs['Roughness'].default_value = 0.8
            else:
                mix = nodes.new('ShaderNodeMixRGB'); mix.inputs[1].default_value = (*md, 1); L.new(d.outputs[1], mix.inputs[0]); L.new(d.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], bsdf.inputs['Base Color'])
        bsdf.inputs['Roughness'].default_value = 0.5 if 'Phong' not in st else 0.7
for m in bpy.data.materials:
    if m.users and m.use_nodes and m.get('shader_type'): setup(m)
sc = bpy.context.scene
vis = [o for o in sc.objects if o.type == 'MESH' and o.get('renderable_index') == 0 and o.users_collection and o.users_collection[0].get('resource_type') in ('GraphicsSpec', 'WheelGraphicsSpec')]
for o in sc.objects: o.hide_render = o not in vis
for c in bpy.context.view_layer.layer_collection.children:
    c.exclude = False
    for cc in c.children: cc.exclude = False; cc.hide_viewport = False
pts = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]; ctr = sum(pts, Vector()) / len(pts)
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.use_ssr = True; sc.eevee.use_bloom = True; sc.eevee.taa_render_samples = 32
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.35, 0.37, 0.4, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.rotation_euler = (math.radians(50), 0, math.radians(30)); sun.data.energy = 3
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x = 1200; sc.render.resolution_y = 700
shots = {'front34': (Vector((-3.8, -4.4, 1.5)), 0, 50), 'rear34': (Vector((3.6, 4.6, 1.6)), 0, 50), 'side': (Vector((-6.0, 0.0, 0.9)), 0, 50)}
wheel = [o for o in vis if '_Rim_front' in o.name and not o.name.endswith('.001')]
if wheel:
    wc = wheel[0].matrix_world.translation
    shots['wheel'] = (wc + Vector((math.copysign(1.3, wc.x), -0.35, 0.15)) - ctr, 1, 50)
for name, (d, is_wheel, lens) in shots.items():
    target = (wheel[0].matrix_world.translation if is_wheel else ctr)
    cam.location = ctr + d; cam.data.lens = lens
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = '%s_%s.png' % (out, name); bpy.ops.render.render(write_still=True)
print('PREVIEW done')
