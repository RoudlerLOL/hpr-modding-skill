"""Exact exporter UV layers on every HPR mesh (in place): UVMap, UV2Map, UV3Map, UV6Map and NOTHING else.
Usage: blender -b <build.blend> --python fix_uv_layers.py -- [--save]
Why: the exporter switches a whole mesh to positional UV handling when it meets an unknown layer name (UVMap.001, UVMap.002,
'UVChannel_1' ...) - in game the UV channels come out ZERO and textured parts/liveries sample one flat spot (Ford GT GTE test:
pink livery, white cabin and engine bay although the textures were in the bundle).
- removes every other layer BY NAME (a fresh lookup per name: removing by saved layer objects leaves a stale layer behind)
- creates missing UV2Map/UV3Map/UV6Map; UV3Map and UV6Map get the UVMap coordinates (livery/wrap shaders sample them);
  an existing UV2Map (AO/lightmap layout) is kept, a new one gets UVMap
- UVMap active + active render. Prints UVL lines."""
import bpy, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hpr_common as H

pos, flags = H.args()
KEEP = ('UVMap', 'UV2Map', 'UV3Map', 'UV6Map')
seen = set(); fixed = 0
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data.name in seen: continue
    me = o.data; seen.add(me.name)
    if not me.uv_layers: continue
    if 'UVMap' not in me.uv_layers:          # the first layer becomes UVMap
        me.uv_layers[0].name = 'UVMap'
    for name in [n for n in me.uv_layers.keys() if n not in KEEP]:
        lay = me.uv_layers.get(name)
        if lay is not None: me.uv_layers.remove(lay); print('UVL %s: removed layer %s' % (o.name, name))
    left = [n for n in me.uv_layers.keys() if n not in KEEP]
    if left: print('ERR %s: could not remove %s' % (o.name, left)); continue
    prim = me.uv_layers['UVMap']
    vals = np.empty(len(prim.data) * 2, dtype=np.float32); prim.data.foreach_get('uv', vals)
    for name in ('UV2Map', 'UV3Map', 'UV6Map'):
        lay = me.uv_layers.get(name); new = lay is None
        if new: lay = me.uv_layers.new(name=name, do_init=False); prim = me.uv_layers['UVMap']
        if name != 'UV2Map' or new: lay.data.foreach_set('uv', vals)
    me.uv_layers.active = me.uv_layers['UVMap']; me.uv_layers['UVMap'].active_render = True
    fixed += 1
print('UVL %d meshes now carry exactly %s' % (fixed, ', '.join(KEEP)))
H.save(flags)
