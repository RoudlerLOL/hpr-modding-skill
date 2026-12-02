"""(a) sync each light material's preview glow nodes to its LightmappedLights*ChannelColour values; (b) black rims."""
import bpy, os, sys, zlib
texdir = sys.argv[sys.argv.index('--') + 1]
def log(*a): print('FIX7', *a)
def new_id(name):
    v = zlib.crc32(name.lower().encode()) & 0xffffffff
    return '_'.join('%02X' % b for b in v.to_bytes(4, 'big'))
CH = {'R': 'LightmappedLightsRedChannelColour', 'G': 'LightmappedLightsGreenChannelColour', 'B': 'LightmappedLightsBlueChannelColour'}
synced = 0
for m in bpy.data.materials:
    if not m.node_tree: continue
    sep = next((n for n in m.node_tree.nodes if n.type in ('SEPRGB', 'SEPARATE_COLOR')), None)
    if not sep: continue
    for out in sep.outputs:
        key = {'R': 'R', 'G': 'G', 'B': 'B', 'Red': 'R', 'Green': 'G', 'Blue': 'B'}.get(out.name)
        if key is None or CH[key] not in m: continue
        col = list(m[CH[key]])[:4]
        for l in out.links:
            mix = l.to_node
            if mix.type != 'MIX_RGB': continue
            # the channel colour is whichever colour input is not black
            a, b = mix.inputs['Color1'], mix.inputs['Color2']
            tgt = b if sum(b.default_value[:3]) >= sum(a.default_value[:3]) else a
            tgt.default_value = col; synced += 1
log('synced', synced, 'glow colour nodes to the game values')
# (b) black rims: darkened copy of the wheel texture, only on the rim material
rim_empty = next(e for e in bpy.data.objects if e.type == 'EMPTY' and e.get('placement') == 'rearright' and e['object_index'] == 1)
rim_mat = rim_empty.children[0].data.materials[0]
node = rim_mat.node_tree.nodes['DiffuseTextureSampler']; src = node.image
w, h = src.size; px = list(src.pixels)
for i in range(0, len(px), 4):
    lum = 0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]
    v = 0.012 + lum * 0.10                 # gloss-black, keeps shading detail
    px[i] = px[i + 1] = px[i + 2] = v
bid = new_id('duerta_rim_black_diffuse'); assert bpy.data.images.get(bid) is None
im = bpy.data.images.new(bid, w, h, alpha=True); im.pixels = px
im.filepath_raw = os.path.join(texdir, bid + '.png'); im.file_format = 'PNG'; im.save(); im.filepath = im.filepath_raw
node.image = im
log('rim material %s: diffuse %s -> black %s (%dx%d); brake disc keeps %s' % (rim_mat.name, src.name, bid, w, h, src.name))
bpy.ops.wm.save_mainfile(); log('SAVED')
