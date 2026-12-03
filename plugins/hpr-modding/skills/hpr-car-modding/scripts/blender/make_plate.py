"""Replace the model's own licence plate with the HPR plate, snapped onto the body (in place).
Usage: blender -b <build.blend> --python make_plate.py -- --reference <ref_slot.blend> [--remove <mat1,mat2,...>] [--at x,y,z --normal x,y,z] [--no-plate] [--save]
1. Removes every source plate face (front and rear) from the build meshes: faces on materials named like a plate
   (licence/license/plate/...), or the materials you list with --remove. Loose plate objects outside the HPR collections go too.
2. Unless --no-plate (race cars without a plate recess): copies the STOCK rear plate of the slot's vanilla car from --reference
   (its geometry, UVs and its own plate material: values + node names), places it at the old rear plate's centre (or --at/--normal),
   snapped by a ray onto the body surface and lifted 1.5 mm so it can't float or sink, and joins it into the body mesh. Only if the
   stock car has no plate: a 2:1 quad on the game plate texture with the 'plate' preset. Prints PLATE lines. Back up first."""
import bpy, bmesh, os, sys, re, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
extra = set(flags['--remove'].split(',')) if isinstance(flags.get('--remove'), str) else set()
veh = H.veh_collection(); body = H.body_mesh()
if veh is None or body is None: raise SystemExit('ERR no HPR structure / body mesh found')
in_veh = set(H.collection_meshes(veh))
def is_plate_mat(m):
    if m is None: return False
    if m.name in extra: return True
    im = H.base_image(m); n = m.name + ' ' + (im.name if im else '')
    if m.get('hpr_preset') in ('plate', 'plate_stock'): return True   # a plate made earlier: replaced, so reruns never stack plates
    return bool(H.PLATE_RX.search(n)) and not H.NOT_PLATE_RX.search(m.name)

# 1. remove loose plate objects and plate faces
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o not in in_veh and (H.PLATE_RX.search(o.name) or any(is_plate_mat(s.material) for s in o.material_slots))]:
    print('PLATE removed loose object', o.name); bpy.data.objects.remove(o)
rear = []   # (centre, normal, area, bbox) of removed rear plate islands
for o in in_veh:
    pm = {i for i, s in enumerate(o.material_slots) if is_plate_mat(s.material)}
    if not pm: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    faces = [f for f in bm.faces if f.material_index in pm]
    mw = o.matrix_world; n3 = mw.inverted().transposed().to_3x3()
    for isl in H.islands(bm, faces):
        a = sum(f.calc_area() for f in isl)
        c = sum((mw @ f.calc_center_median() * f.calc_area() for f in isl), Vector()) / max(a, 1e-9)
        n = sum(((n3 @ f.normal) * f.calc_area() for f in isl), Vector()).normalized()
        pts = [mw @ v.co for f in isl for v in f.verts]
        if c.y > 0: rear.append((c, n, a, pts))
    bmesh.ops.delete(bm, geom=faces, context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    print('PLATE removed %d source plate faces from %s (materials %s)' % (len(faces), o.name, [o.material_slots[i].name for i in pm]))

if '--no-plate' in flags:
    print('PLATE none added (--no-plate)')
else:
    if isinstance(flags.get('--at'), str):
        C = Vector(map(float, flags['--at'].split(','))); N = Vector(map(float, flags.get('--normal', '0,1,0').split(','))).normalized(); W = 0.30
    elif rear:
        c, N, a, pts = max(rear, key=lambda r: r[2]); C = c
        right = Vector((0, 0, 1)).cross(N).normalized(); up = N.cross(right).normalized()
        w_old = max(p.dot(right) for p in pts) - min(p.dot(right) for p in pts); h_old = max(p.dot(up) for p in pts) - min(p.dot(up) for p in pts)
        W = min(0.30, w_old, 2 * h_old) if w_old > 0.05 else 0.30
    else:
        raise SystemExit('ERR no source rear plate found: pass --at x,y,z --normal x,y,z (rear centre of the plate recess), or --no-plate')
    if N.y < 0: N = -N                      # rear plate faces backwards (+Y)
    right = Vector((0, 0, 1)).cross(N).normalized(); up = N.cross(right).normalized()
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, nrm, fi, ob, _ = bpy.context.scene.ray_cast(dg, C + N * 0.25, -N, distance=0.6)
    if hit:
        if nrm.dot(N) < 0: nrm = -nrm
        if nrm.dot(N) > 0.5: N = nrm.normalized()          # follow the body's own angle at the plate (recesses are tilted)
        right = Vector((0, 0, 1)).cross(N).normalized(); up = N.cross(right).normalized()
        C = loc; print('PLATE snapped onto %s (surface tilted %.0f deg from straight back)' % (ob.name, math.degrees(math.acos(max(-1.0, min(1.0, N.y))))))
    else:
        print('WARN no body surface behind the plate position: check --at/--normal')

    def lift(world_pts):
        """Push the whole plate out along N until every point is >= 1.5 mm in front of the body (never floating, never sunk)."""
        need = 0.0
        for p in world_pts:
            h, l, *_ = bpy.context.scene.ray_cast(dg, p + N * 0.05, -N, distance=0.1)
            if h: need = max(need, 0.0015 - (p - l).dot(N))
        return [p + N * need for p in world_pts], need
    # --- the STOCK plate of the slot's vanilla car: its geometry, UVs and material (values + node names)
    stock = None
    if isinstance(flags.get('--reference'), str):
        R = H.load_reference(flags['--reference'])
        cands = []
        # the WHOLE stock rear plate (all its faces, every strip) from the full-detail body (LOD0) of the stock car
        body_lod0 = [o for o in R.objects if o.type == 'MESH' and o.get('renderable_index', 0) == 0 and o.parent is not None
                     and o.parent.get('object_index') is not None and not o.parent.get('placement')]
        for ro in body_lod0:
            slots = [s.material for s in ro.material_slots]
            pidx = {i for i, m in enumerate(slots) if m and m.node_tree and any(n.type == 'TEX_IMAGE' and n.name == 'DiffuseTextureSampler' and n.image and n.image.name.startswith(H.PLATE_TEX) for n in m.node_tree.nodes)}
            if not pidx: continue
            rb = bmesh.new(); rb.from_mesh(ro.data); rb.transform(ro.matrix_world); rb.normal_update(); rb.faces.ensure_lookup_table()
            faces = [f for f in rb.faces if f.material_index in pidx and f.calc_center_median().y > 0]
            if faces:
                a = sum(f.calc_area() for f in faces); c = sum((f.calc_center_median() * f.calc_area() for f in faces), Vector()) / max(a, 1e-9)
                cands.append((a, c, faces, rb, ro, slots[faces[0].material_index]))
        if cands:
            stock = max(cands, key=lambda x: x[0])
        else:
            print('WARN the reference car has no rear plate: falling back to a 2:1 quad on the plate preset')
    else:
        print('WARN no --reference: falling back to a 2:1 quad on the plate preset (pass the slot reference to use the stock plate)')

    bm = bmesh.new(); bm.from_mesh(body.data); inv = body.matrix_world.inverted()
    uvl = {l.name: l for l in bm.loops.layers.uv.values()}; col = list(bm.loops.layers.color.values())
    if stock:
        a, c_r, isl, rb, ro, smat = stock
        n_r = sum((f.normal * f.calc_area() for f in isl), Vector()).normalized()
        if n_r.y < 0: n_r = -n_r
        r_r = Vector((0, 0, 1)).cross(n_r).normalized(); u_r = n_r.cross(r_r).normalized()
        pts = [v.co for f in isl for v in f.verts]
        w_st = max(p.dot(r_r) for p in pts) - min(p.dot(r_r) for p in pts)
        k = 1.0   # literally the vanilla plate: never rescaled
        mat = bpy.data.materials.get(smat.name.split('.')[0]) or smat   # reuse the stock plate material if it's already here (no .001)
        if mat is not smat and smat.users == 0: bpy.data.materials.remove(smat)
        if mat.name not in [s.name for s in body.material_slots]: body.data.materials.append(mat)
        mi = [s.name for s in body.material_slots].index(mat.name)
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image is not None and n.image.get('is_shared_asset'): n.image = H.lib_image(n.image.name.split('.')[0])
        mat['hpr_preset'] = 'plate_stock'
        lmn = mat.node_tree.nodes.get('LightmapLightsTextureSampler')
        lst = H.image_stats(lmn.image) if lmn is not None and lmn.image is not None else None
        if lmn is not None and not (lst and lst[1] > 0.05):   # stock plate unlit -> lights up with the headlights (G)
            lmn.image = H.solid_image((0, 0.11, 0, 1), H.texture_dir(flags), size=16, gradient=(1, 0.11, 0.29))
            print('PLATE lightmap %s: green gradient 0.11-0.29, lights up with the headlights' % lmn.image.name)
        ruv = {l.name: l for l in rb.loops.layers.uv.values()}
        sverts = list({v for f in isl for v in f.verts})
        wpos = [C + right * ((v.co - c_r).dot(r_r) * k) + up * ((v.co - c_r).dot(u_r) * k) + N * (v.co - c_r).dot(n_r) for v in sverts]
        wpos, pushed = lift(wpos); print('PLATE lifted %.1f mm so every corner clears the body by 1.5 mm' % (pushed * 1000))
        vmap = {v: bm.verts.new(inv @ p) for v, p in zip(sverts, wpos)}
        for f in isl:
            vs = [vmap[v] for v in f.verts]
            nf = bm.faces.new(vs); nf.material_index = mi
            for lo, ln in zip(f.loops, nf.loops):
                for name, lay in uvl.items():
                    src = ruv.get(name) or next(iter(ruv.values()), None)
                    if src is not None: ln[lay].uv = lo[src].uv
                for lay in col: ln[lay] = (1, 1, 1, 1)
        print('PLATE stock plate of the reference (%d faces, material %s, %s), scale %.2f' % (len(isl), mat.name, mat.get('shader_type'), k))
        bm.to_mesh(body.data); bm.free(); body.data.update()
    else:
        Hh = W / 2
        corners = [C - right * W / 2 - up * Hh / 2, C + right * W / 2 - up * Hh / 2, C + right * W / 2 + up * Hh / 2, C - right * W / 2 + up * Hh / 2]
        pm = bpy.data.materials.new(H.new_hex_id()); body.data.materials.append(pm)
        mi = [s.name for s in body.material_slots].index(pm.name)
        corners, pushed = lift(corners)
        f = bm.faces.new([bm.verts.new(inv @ p) for p in corners]); f.material_index = mi
        for lay in uvl.values():
            for l, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[lay].uv = uv
        for lay in col:
            for l in f.loops: l[lay] = (1, 1, 1, 1)
        bmesh.ops.triangulate(bm, faces=[f]); bm.to_mesh(body.data); bm.free(); body.data.update()
        sys.argv = sys.argv[:sys.argv.index('--') + 1] + ['plate', pm.name]
        import runpy; runpy.run_path(os.path.join(H.HERE, 'apply_preset.py'), run_name='__main__')
        print('PLATE built a %.0f x %.0f mm quad on the plate preset' % (W * 1000, Hh * 1000))
    print('PLATE at (%.3f, %.3f, %.3f) on %s' % (C.x, C.y, C.z, body.name))
H.save(flags)
