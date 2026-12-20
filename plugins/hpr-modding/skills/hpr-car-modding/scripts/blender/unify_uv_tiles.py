"""Tiled UVs that survive the export (in place). The exporter writes ONE UV per vertex (the first face it meets wins).
Usage: blender -b <build.blend> --python unify_uv_tiles.py -- [--save]
Why: wrapping UVs face by face (subtracting whole tiles so they start at 0) looks perfect in Blender, but faces that share a vertex
then disagree by whole tiles, and in game the pattern is scrambled (Charger EV: carbon mirrors and roof became a maze).
- walks each connected piece per material and moves whole faces by whole tiles until every shared vertex agrees (same look)
- brings each piece back near 0; UV3Map/UV6Map get the same moves as UVMap (they must hold the same coordinates)
Prints UVT lines; exits 1 and saves nothing if a clash is left (a real seam: split the edge there). audit_build.py checks it too."""
import bpy, os, sys
import numpy as np
from collections import deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H
pos, flags = H.args(); left = 0; seen = set()
for o in H.collection_meshes(H.veh_collection()):
    me = o.data
    if me.name in seen or 'UVMap' not in me.uv_layers: continue
    seen.add(me.name); before = H.uv_clashes(me)
    if not before: continue
    n = len(me.loops); V = np.empty(n, np.int64); me.loops.foreach_get('vertex_index', V)
    nf = len(me.polygons); st = np.empty(nf, np.int64); tot = np.empty(nf, np.int64); mi = np.empty(nf, np.int64)
    me.polygons.foreach_get('loop_start', st); me.polygons.foreach_get('loop_total', tot); me.polygons.foreach_get('material_index', mi)
    F = np.empty(n, np.int64)
    for i in range(nf): F[st[i]:st[i] + tot[i]] = i
    U = np.empty(n * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', U); U = U.reshape(-1, 2).astype(np.float64)
    at = {}
    for l in range(n): at.setdefault((int(V[l]), int(mi[F[l]])), []).append(l)
    off = np.zeros((nf, 2)); done = ~np.isin(mi, [i for i, m in enumerate(me.materials) if m and m.name in before])   # only the clashing materials
    for f0 in range(nf):
        if done[f0]: continue
        done[f0] = True; q = deque([f0]); comp = [f0]
        while q:
            f = q.popleft()
            for l in range(st[f], st[f] + tot[f]):
                for k in at[(int(V[l]), int(mi[f]))]:
                    g = F[k]
                    if done[g]: continue
                    d = U[l] + off[f] - U[k]; r = np.round(d)
                    if np.abs(d - r).max() > 2e-3: continue      # not a whole tile: a real seam, reached another way or reported below
                    off[g] = r; done[g] = True; q.append(g); comp.append(g)
        ls = np.concatenate([np.arange(st[f], st[f] + tot[f]) for f in comp]); W = U[ls] + off[F[ls]]
        if len(comp) > 1: off[comp] -= np.floor((W.min(0) + W.max(0)) / 2)
    mv = off[F]
    for name in ('UVMap', 'UV3Map', 'UV6Map'):
        lay = me.uv_layers.get(name)
        if lay is None: continue
        a = np.empty(n * 2, np.float32); lay.data.foreach_get('uv', a); a = a.reshape(-1, 2).astype(np.float64)
        same = np.abs(a - U).max(1) <= 1e-4; other = int((~same & (mv != 0).any(1)).sum())     # corners with their own UVs here (plate) stay
        if other: print('UVT NOTE %s: %d corners of %s differ from UVMap, left alone' % (o.name, other, name))
        lay.data.foreach_set('uv', (a + mv * same[:, None]).astype(np.float32).ravel())
    me.update(); after = H.uv_clashes(me); left += sum(after.values())
    print('UVT %s: clashing vertices %d -> %d%s' % (o.name, sum(before.values()), sum(after.values()), '  LEFT: %s' % after if after else ''))
if left: print('UVT ERR %d clashes left, nothing saved' % left); sys.exit(1)
H.save(flags)
