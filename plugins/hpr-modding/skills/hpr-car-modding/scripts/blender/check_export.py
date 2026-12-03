"""Exporter probe (read-only): runs the REAL exporter's mesh reader on a sample of every textured material and checks the UV
channels it would write. A good Blender render + a passing audit is NOT proof: the Ford GT GTE exported with zeroed UV channels.
Usage: blender -b <build.blend> --python check_export.py
Channel 1 (UVMap) must be non-zero for every textured material; channels 3 and 6 too for Livery/Wrap/PaintGloss shaders.
Prints EXP lines and 'EXPORT PROBE PASS|FAIL'. finish_and_export.py runs it before exporting."""
import bpy, bmesh, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H
sys.path.insert(0, H.ADDONS)
import export_hpr_models as ex

LIB = os.path.join(H.ADDONS, 'NeedForSpeedHotPursuit', 'NFSHPR_Library_PC')
fails = 0; done = set()
for o in H.collection_meshes(H.sub('_Graphics')):
    if o.get('renderable_index', 0) != 0 or o.data.name in done: continue
    done.add(o.data.name)
    want = {}
    for i, s in enumerate(o.material_slots):
        m = s.material
        if not m or not m.node_tree: continue
        d = m.node_tree.nodes.get('DiffuseTextureSampler')
        if d is None or d.image is None or max(d.image.size) <= 4: continue
        st = str(m.get('shader_type', ''))
        want[i] = (m.name, (1, 3, 6) if any(k in st for k in ('Livery', 'Wrap', 'PaintGloss')) else (1,))
    if not want: continue
    keep = set(); cnt = {i: 0 for i in want}
    for p in o.data.polygons:
        if p.material_index in want and cnt[p.material_index] < 120: keep.add(p.index); cnt[p.material_index] += 1
    tmp = o.copy(); tmp.data = o.data.copy(); bpy.context.scene.collection.objects.link(tmp)
    bm = bmesh.new(); bm.from_mesh(tmp.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES'); bm.to_mesh(tmp.data); bm.free()
    try:
        info, indices, vertices, *rest = ex.read_object(tmp, 'GraphicsSpec', LIB, False)
        for rec, verts in zip(info, vertices):
            if not rec: continue
            name = rec[1]; chans = next((c for n, c in want.values() if n == name), (1,))
            rows = list(verts[0].values())
            nz = {c: sum(abs(r[4 + c][0]) + abs(r[4 + c][1]) > 1e-5 for r in rows) for c in (1, 2, 3, 6)}
            bad = [c for c in chans if nz[c] == 0]
            if bad: fails += 1; print('EXP FAIL %s on %s: exported UV channel(s) %s are ALL ZERO (%d verts) -> fix_uv_layers.py, then restore_uvs.py' % (name, o.name, bad, len(rows)))
            else: print('EXP ok   %s on %s: non-zero verts per channel %s' % (name, o.name, nz))
    except Exception as e:
        fails += 1; print('EXP FAIL %s: exporter reader error %s' % (o.name, e))
    finally:
        me = tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me)
print('EXPORT PROBE %s: %d fail' % ('PASS' if not fails else 'FAIL', fails))
sys.exit(1 if fails else 0)
