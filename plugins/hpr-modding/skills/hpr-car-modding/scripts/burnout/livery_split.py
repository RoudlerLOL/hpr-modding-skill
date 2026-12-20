"""blender -b <racer.blend> --python livery_split.py -- [clear_red]
Generic version of p12_fix.py (user preference for racers): paint = pure paint (livery alpha -> 0), Burnout livery as a
1.5 mm overlay copy of the livery-carrying faces with a non-paintable 1Bit decal material (alpha-tested). Window glass
see-through. 'clear_red' also makes red-painted livery parts paintable (P12 exhaust housings). New items get IDs later."""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
CLEAR_RED = 'clear_red' in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else False
decal_ref = next((m for m in bpy.data.materials if m.users and m.get('shader_type') == 'Vehicle_1Bit_Textured_NormalMapped_Emissive_AO_Livery'), None)
assert decal_ref, 'no 1Bit decal material to copy'
for ob in [o for o in bpy.data.objects if o.type == 'MESH']:
    me = ob.data
    for pi, pm in list(enumerate(me.materials)):
        if not pm or 'PaintGloss' not in str(pm.get('shader_type', '')) or 'Livery' not in str(pm.get('shader_type', '')): continue
        n = pm.node_tree.nodes.get('DiffuseTextureSampler')
        if not n or not n.image: continue
        liv = n.image; W_, H_ = liv.size
        px = np.array(liv.pixels[:], dtype=np.float32).reshape(H_, W_, 4)
        ov = px.copy()
        if CLEAR_RED: ov[(px[..., 0] > 0.25) & (px[..., 1] < 0.1) & (px[..., 2] < 0.1), 3] = 0.0
        ov[..., 3] = np.where(ov[..., 3] > 0.5, 1.0, 0.0)
        if ov[..., 3].sum() == 0: continue
        oim = bpy.data.images.new(liv.name + '_overlay', W_, H_, alpha=True); oim.pixels = ov.ravel(); oim.pack()
        pp = px.copy(); pp[..., 3] = 0.0; liv.pixels = pp.ravel(); liv.pack()
        dm = decal_ref.copy(); dm.name = pm.name + '_LiveryOverlay'; dm['is_shared_asset'] = False
        for t in dm.node_tree.nodes:
            if t.type == 'TEX_IMAGE' and t.name == 'DiffuseTextureSampler': t.image = oim
        me.materials.append(dm); di = len(me.materials) - 1
        mask = ov[..., 3]; sat = np.pad(mask.astype(np.int64), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        def any_liv(uvs):
            us = [u % 1.0 for u, v in uvs]; vs = [v % 1.0 for u, v in uvs]
            x0, x1 = int(min(us) * (W_ - 1)), int(max(us) * (W_ - 1)) + 1; y0, y1 = int(min(vs) * (H_ - 1)), int(max(vs) * (H_ - 1)) + 1
            return sat[y1, x1] - sat[y0, x1] - sat[y1, x0] + sat[y0, x0] > 0
        bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv['UV3Map']
        sel = [f for f in bm.faces if f.material_index == pi and any_liv([tuple(l[uvl].uv) for l in f.loops])]
        if not sel: bm.free(); continue
        dup = bmesh.ops.duplicate(bm, geom=sel + list({e for f in sel for e in f.edges}) + list({v for f in sel for v in f.verts}))
        nf = [g for g in dup['geom'] if isinstance(g, bmesh.types.BMFace)]
        uv0l = bm.loops.layers.uv[0]   # the 1Bit decal shader samples UV set 0; the Burnout livery lives on UV3Map
        for f in nf:
            f.material_index = di
            for l in f.loops: l[uv0l].uv = l[uvl].uv
        for v in [g for g in dup['geom'] if isinstance(g, bmesh.types.BMVert)]:
            v.co += sum((f.normal for f in v.link_faces), Vector()).normalized() * 0.0015
        bm.to_mesh(me); bm.free()
        print('SPLIT %s / %s: %d overlay faces, paint now pure' % (ob.name, pm.name, len(nf)))
for m in bpy.data.materials:
    if m.users and str(m.get('shader_type', '')).startswith('Vehicle_Glass_Emissive_Coloured_Singlesided'):
        g = list(m.get('mGlassControls', [0, 0, 0, 0]))
        if g[3] < 0.1: m['mGlassControls'] = [0.05, 0.4, 3.0, 0.25]; m['mGlassColour'] = [0.0, 0.003, 0.004, 1.0]
bpy.ops.wm.save_mainfile()
