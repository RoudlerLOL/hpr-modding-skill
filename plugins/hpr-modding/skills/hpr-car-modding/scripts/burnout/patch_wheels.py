"""blender -b <ID'd car.blend> --python patch_wheels.py -- <bpr.blend> <burnout rim diffuse image> <vanilla donor.blend> <vanilla RIMALPHA material> <PFX>
Burnout rims are a flat disc whose diffuse ALPHA cuts out the spokes. The first builds put them on the opaque HPR rim
shader with the texture forced opaque -> solid disc. This patch (on the user's ID'd file, back it up first):
* rim faces whose UV area straddles the alpha cutout get a new Vehicle_Wheel_1Bit_Alpha material (copy of the vanilla
  donor's) with the Burnout rim texture WITH alpha (HPR alpha-tests it); other rim faces stay on the opaque rim material
* tyre faces near the axle (Burnout's built-in brake disc, drawn with the tyre texture) are removed; HPR's own disc stays
New: 1 material + 1 image -> the user generates IDs for them."""
import bpy, bmesh, sys, math, numpy as np
bpr, rim_img, donor, ra_name, PFX = sys.argv[sys.argv.index('--') + 1:]

with bpy.data.libraries.load(bpr) as (s, d): d.images = [rim_img]
src = d.images[0]; W, H = src.size
A = np.array(src.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., 3]
alpha_img = bpy.data.images.new(PFX + '_rim_alpha', W, H, alpha=True); alpha_img.pixels = src.pixels[:]
alpha_img.pack(); bpy.data.images.remove(src)
with bpy.data.libraries.load(donor) as (s, d): d.materials = [ra_name]
ra = d.materials[0].copy(); ra.name = PFX + '_RimAlpha'; ra['is_shared_asset'] = False
for n in ra.node_tree.nodes:
    if n.type == 'TEX_IMAGE':
        if n.name == 'DiffuseTextureSampler': n.image = alpha_img
        elif n.image is not None and not n.image.get('is_shared_asset', False): n.image = None   # donor-baked maps go
print('WHL RimAlpha', ra.get('shader_type'), [(n.name, n.image and n.image.name) for n in ra.node_tree.nodes if n.type == 'TEX_IMAGE'])

solid = A >= 0.5
sat = np.pad(solid.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
def mixed(uvs):
    us = [u % 1.0 if u != 1.0 else 1.0 for u, v in uvs]; vs = [v % 1.0 if v != 1.0 else 1.0 for u, v in uvs]
    x0, x1 = int(min(us) * (W - 1)), int(max(us) * (W - 1)) + 1; y0, y1 = int(min(vs) * (H - 1)), int(max(vs) * (H - 1)) + 1
    n = sat[y1, x1] - sat[y0, x1] - sat[y1, x0] + sat[y0, x0]
    return 0 < n < (x1 - x0) * (y1 - y0)

done = set()
for ob in [o for o in bpy.data.objects if o.type == 'MESH']:
    me = ob.data
    if me.name in done or not me.materials or not me.materials[0]: continue
    st = me.materials[0].get('shader_type', '')
    if st == 'Vehicle_Wheel_Opaque':
        done.add(me.name)
        me.materials.append(ra); uv = me.uv_layers['UVMap'].data; k = 0
        for p in me.polygons:
            if mixed([tuple(uv[li].uv) for li in p.loop_indices]): p.material_index = 1; k += 1
        print('WHL rim %s: %d of %d faces -> alpha' % (me.name, k, len(me.polygons)))
    elif st == 'Vehicle_Tyre':
        done.add(me.name)
        bm = bmesh.new(); bm.from_mesh(me)
        ext = [max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts) for i in range(3)]
        ax = ext.index(min(ext)); a, b = [i for i in range(3) if i != ax]   # axle = thinnest axis
        cen = [(max(v.co[i] for v in bm.verts) + min(v.co[i] for v in bm.verts)) / 2 for i in range(3)]
        r = lambda c: math.hypot(c[a] - cen[a], c[b] - cen[b])
        R = max(r(v.co) for v in bm.verts)
        cut = [f for f in bm.faces if r(f.calc_center_median()) < 0.55 * R]
        if cut:
            bmesh.ops.delete(bm, geom=cut, context='FACES'); bm.to_mesh(me)
        bm.free()
        print('WHL tyre %s: removed %d axle faces (Burnout brake disc)' % (me.name, len(cut)))
bpy.ops.wm.save_mainfile()
print('WHL saved')
